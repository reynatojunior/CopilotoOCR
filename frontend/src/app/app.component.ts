import { CommonModule } from '@angular/common';
import { Component, OnDestroy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSelectModule } from '@angular/material/select';

type Side = 'front' | 'back' | 'unknown';
type FieldKey = 'nome' | 'cpf' | 'rg' | 'data_nascimento';

interface Evidence {
  raw_text: string;
  ocr_score: number;
  bbox: number[][];
  side: Side;
}

interface ExtractedFields {
  nome: string | null;
  cpf: string | null;
  rg: string | null;
  data_nascimento: string | null;
  filiacao: string[];
  numero_registro_cnh: string | null;
}

interface ExtractionResponse {
  schema_version: '1.0';
  document_type: string;
  fields: ExtractedFields;
  evidence: Record<string, Evidence[]>;
  raw_candidates: Record<string, string[]>;
  warnings: string[];
  requires_human_review: true;
  image: { width: number; height: number; transformations: string[] };
  processing_ms: number;
}

interface DraftFields {
  nome: string;
  cpf: string;
  rg: string;
  data_nascimento: string;
  filiacao: string[];
}

const MAX_FILE_BYTES = 10 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png']);
const FILE_VALIDATION_CODES = new Set([
  'empty_file', 'file_size_limit_exceeded', 'pixel_limit_exceeded',
  'mime_signature_mismatch', 'unsupported_mime_type', 'unsupported_image_format',
  'corrupt_image',
]);
const ERROR_MESSAGES: Record<string, string> = {
  empty_file: 'O arquivo está vazio. Escolha outra imagem.',
  file_size_limit_exceeded: 'A imagem excede o limite de 10 MB.',
  pixel_limit_exceeded: 'A imagem tem pixels demais. Reduza a resolução.',
  mime_signature_mismatch: 'O arquivo tem um formato diferente do declarado. Abra a imagem e exporte uma nova cópia em JPEG ou PNG; mudar só a extensão não converte o arquivo.',
  unsupported_mime_type: 'Envie uma imagem JPEG ou PNG.',
  unsupported_image_format: 'Formato de imagem não suportado.',
  corrupt_image: 'A imagem não pôde ser aberta. Escolha outra foto.',
  ocr_busy: 'O OCR está processando outra imagem. Tente novamente em instantes.',
  ocr_engine_unavailable: 'O motor OCR local está indisponível. Confira os pesos e o backend.',
  ocr_timeout: 'O processamento excedeu o tempo limite. Tente novamente.',
  ocr_processing_error: 'Não foi possível processar a imagem.',
};

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule, MatButtonModule, MatCardModule, MatFormFieldModule,
    MatIconModule, MatInputModule, MatProgressSpinnerModule, MatSelectModule],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent implements OnDestroy {
  readonly fields: { key: FieldKey; label: string; hint: string }[] = [
    { key: 'nome', label: 'Nome', hint: 'Transcrição do nome no documento' },
    { key: 'cpf', label: 'CPF', hint: 'Confira todos os dígitos' },
    { key: 'rg', label: 'RG', hint: 'Texto observado, sem autenticação' },
    { key: 'data_nascimento', label: 'Data de nascimento', hint: 'Formato AAAA-MM-DD' },
  ];

  selectedFile: File | null = null;
  previewUrl: string | null = null;
  side: Side = 'front';
  loading = false;
  error = '';
  result: ExtractionResponse | null = null;
  extractionFailed = false;
  fileRejected = false;
  fileErrorCode = '';
  manualMode = false;
  draft: DraftFields = this.emptyDraft();
  reviewed = false;
  confirmed = false;
  private abortController: AbortController | null = null;

  get canSubmit(): boolean {
    return !!this.selectedFile && !this.loading && !this.manualMode && !this.fileRejected;
  }
  get hasOcrFields(): boolean {
    const fields = this.result?.fields;
    return !!fields && !!(fields.nome || fields.cpf || fields.rg || fields.data_nascimento ||
      fields.filiacao.length);
  }
  get incompleteReading(): boolean {
    return !!this.result && (!this.result.fields.nome || !this.result.fields.cpf ||
      !this.result.fields.rg || !this.result.fields.data_nascimento ||
      !this.result.fields.filiacao.length);
  }
  get uncertainReading(): boolean {
    return !!this.result?.warnings.some(code =>
      /_(score_baixo|ambiguo|ambigua|invalido|invalida)$/.test(code));
  }
  get showChoice(): boolean {
    return !this.manualMode &&
      (this.fileRejected || this.extractionFailed || this.incompleteReading || this.uncertainReading);
  }
  get hasDraftData(): boolean {
    return !!(this.draft.nome.trim() || this.draft.cpf.trim() || this.draft.rg.trim() ||
      this.draft.data_nascimento.trim() || this.draft.filiacao.some(value => value.trim()));
  }
  get canConfirm(): boolean {
    return (!!this.result || this.manualMode) && !this.showChoice && this.hasDraftData &&
      this.reviewed && !this.loading;
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file || this.loading) return;
    if (!ACCEPTED_TYPES.has(file.type)) {
      this.error = 'Escolha uma imagem JPEG ou PNG.';
      return;
    }
    if (!file.size || file.size > MAX_FILE_BYTES) {
      this.error = 'A imagem deve ter entre 1 byte e 10 MB.';
      return;
    }
    this.clearResult();
    this.clearPreview();
    this.error = '';
    this.selectedFile = file;
    this.previewUrl = URL.createObjectURL(file);
  }

  async extract(): Promise<void> {
    if (!this.canSubmit || !this.selectedFile) return;
    this.clearResult();
    this.error = '';
    this.loading = true;
    this.abortController = new AbortController();
    const body = new FormData();
    body.append('image', this.selectedFile);
    try {
      const response = await fetch(`/api/v1/documents/extract?side=${this.side}`, {
        method: 'POST', body, signal: this.abortController.signal,
      });
      const payload = await response.json();
      if (!response.ok) {
        const code = payload?.detail?.code as string | undefined;
        this.error = (code && ERROR_MESSAGES[code]) || 'O servidor não conseguiu analisar a imagem.';
        this.fileRejected = !!code && FILE_VALIDATION_CODES.has(code);
        this.fileErrorCode = code ?? '';
        this.extractionFailed = !this.fileRejected;
        return;
      }
      this.result = payload as ExtractionResponse;
      this.draft = {
        nome: this.result.fields.nome ?? '',
        cpf: this.result.fields.cpf ?? '',
        rg: this.result.fields.rg ?? '',
        data_nascimento: this.result.fields.data_nascimento ?? '',
        filiacao: [...this.result.fields.filiacao, '', ''].slice(
          0, Math.max(2, this.result.fields.filiacao.length)),
      };
    } catch (error) {
      this.error = (error as Error).name === 'AbortError'
        ? 'Envio cancelado. O processamento no servidor pode continuar por alguns instantes.'
        : 'Não foi possível conectar ao backend local. Confira se ele está em 127.0.0.1:8101.';
      this.extractionFailed = true;
    } finally {
      this.loading = false;
      this.abortController = null;
    }
  }

  cancel(): void { this.abortController?.abort(); }
  startManualEntry(): void {
    this.manualMode = true;
    this.extractionFailed = false;
    this.fileRejected = false;
    this.fileErrorCode = '';
    this.error = '';
    this.reviewed = false;
    this.confirmed = false;
  }
  markEdited(): void { this.confirmed = false; this.reviewed = false; }
  addFiliation(): void { this.draft.filiacao.push(''); this.markEdited(); }
  removeFiliation(index: number): void { this.draft.filiacao.splice(index, 1); this.markEdited(); }
  confirmReview(): void { if (this.canConfirm) this.confirmed = true; }

  downloadReviewedJson(): void {
    if (!this.confirmed || (!this.result && !this.manualMode)) return;
    const fields = {
      nome: this.draft.nome.trim() || null,
      cpf: this.draft.cpf.trim() || null,
      rg: this.draft.rg.trim() || null,
      data_nascimento: this.draft.data_nascimento.trim() || null,
      filiacao: this.draft.filiacao.map(value => value.trim()).filter(Boolean),
      numero_registro_cnh: this.result?.fields.numero_registro_cnh ?? null,
    };
    const human_review = { confirmed: true, confirmed_at: new Date().toISOString() };
    const reviewed = this.manualMode
      ? {
          review_schema_version: '1.0',
          entry_mode: this.hasOcrFields ? 'manual_completion' : 'manual',
          validation_status: 'not_validated',
          fields,
          human_review,
          ...(this.result ? { ocr_result: this.result } : {}),
        }
      : { ...this.result, entry_mode: 'ocr_reviewed', fields, human_review };
    const url = URL.createObjectURL(new Blob([JSON.stringify(reviewed, null, 2)],
      { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'copilotoocr-revisado.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  candidatesFor(key: string): string {
    return this.result?.raw_candidates[key]?.join(' · ') || 'Nenhum candidato encontrado';
  }
  evidenceCount(key: string): number { return this.result?.evidence[key]?.length ?? 0; }
  trackByIndex(index: number): number { return index; }
  warningText(code: string): string {
    const labels: Record<string, string> = {
      tipo_nao_confirmado: 'Tipo do documento não confirmado',
      rotulo_sem_valor: 'Há rótulo sem valor associado',
      cpf_ausente: 'CPF não encontrado',
      cpf_invalido: 'CPF encontrado, mas inválido',
      cpf_ambiguo: 'Mais de um CPF possível',
      nome_ausente: 'Nome não encontrado',
      rg_ausente: 'RG não encontrado',
      data_nascimento_ausente: 'Data de nascimento não encontrada',
      filiacao_ausente: 'Filiação não encontrada',
      nome_score_baixo: 'Nome com baixa confiança de leitura',
      cpf_score_baixo: 'CPF com baixa confiança de leitura',
      rg_score_baixo: 'RG com baixa confiança de leitura',
      data_nascimento_score_baixo: 'Data com baixa confiança de leitura',
      filiacao_score_baixo: 'Filiação com baixa confiança de leitura',
    };
    return labels[code] ?? code.replaceAll('_', ' ');
  }

  ngOnDestroy(): void { this.cancel(); this.clearPreview(); }
  private emptyDraft(): DraftFields {
    return { nome: '', cpf: '', rg: '', data_nascimento: '', filiacao: ['', ''] };
  }
  private clearResult(): void {
    this.result = null;
    this.extractionFailed = false;
    this.fileRejected = false;
    this.fileErrorCode = '';
    this.manualMode = false;
    this.draft = this.emptyDraft();
    this.reviewed = false;
    this.confirmed = false;
  }
  private clearPreview(): void {
    if (this.previewUrl) URL.revokeObjectURL(this.previewUrl);
    this.previewUrl = null;
  }
}
