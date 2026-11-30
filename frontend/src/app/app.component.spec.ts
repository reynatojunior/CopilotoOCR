import { provideNoopAnimations } from '@angular/platform-browser/animations';
import { TestBed } from '@angular/core/testing';
import { AppComponent } from './app.component';

const successPayload = {
  schema_version: '1.0', document_type: 'unknown',
  fields: { nome: 'PESSOA ÁUREA', cpf: '900.000.001-75', rg: 'FIC-123',
    data_nascimento: '1990-05-15', filiacao: ['MARIA ÁUREA'], numero_registro_cnh: null },
  evidence: { nome: [{ raw_text: 'PESSOA ÁUREA', ocr_score: 0.99,
    bbox: [[0, 0], [10, 0], [10, 10], [0, 10]], side: 'front' }] },
  raw_candidates: { nome: ['PESSOA ÁUREA'] }, warnings: [],
  requires_human_review: true, image: { width: 40, height: 20, transformations: ['clahe_l_channel'] },
  processing_ms: 100,
};

describe('AppComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AppComponent], providers: [provideNoopAnimations()],
    }).compileComponents();
  });

  it('shows the file picker and review workflow', () => {
    const fixture = TestBed.createComponent(AppComponent);
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    expect(page.textContent).toContain('Da imagem aos dados');
    expect(page.querySelector('input[type=file]')).toBeTruthy();
    expect(page.textContent).toContain('Os campos aparecerão aqui');
  });

  it('rejects an unsupported file before sending', () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    const input = { files: [new File(['x'], 'arquivo.txt', { type: 'text/plain' })], value: 'x' };
    component.onFileSelected({ target: input } as unknown as Event);
    expect(component.selectedFile).toBeNull();
    expect(component.error).toContain('JPEG ou PNG');
  });

  it('uploads selected image and requires explicit review', async () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    component.selectedFile = new File(['image'], 'sintetico.png', { type: 'image/png' });
    const fetchSpy = spyOn(window, 'fetch').and.returnValue(Promise.resolve({
      ok: true, json: async () => successPayload,
    } as Response));

    await component.extract();

    expect(fetchSpy).toHaveBeenCalled();
    expect(fetchSpy.calls.mostRecent().args[0]).toBe('/api/v1/documents/extract?side=front');
    expect(component.draft.nome).toBe('PESSOA ÁUREA');
    expect(component.canConfirm).toBeFalse();
    component.reviewed = true;
    component.confirmReview();
    expect(component.confirmed).toBeTrue();
    component.draft.nome = 'CORRIGIDO';
    component.markEdited();
    expect(component.confirmed).toBeFalse();
    expect(component.reviewed).toBeFalse();
  });

  it('maps server error codes to a clear message', async () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    component.selectedFile = new File(['image'], 'sintetico.png', { type: 'image/png' });
    spyOn(window, 'fetch').and.returnValue(Promise.resolve({
      ok: false, json: async () => ({ detail: { code: 'ocr_busy' } }),
    } as Response));

    await component.extract();

    expect(component.result).toBeNull();
    expect(component.error).toContain('processando outra imagem');
    expect(component.showChoice).toBeTrue();
    component.startManualEntry();
    expect(component.manualMode).toBeTrue();
    expect(component.canConfirm).toBeFalse();
    component.draft.nome = 'NOME DIGITADO';
    component.reviewed = true;
    expect(component.canConfirm).toBeTrue();
  });

  it('keeps a rejected file separate from an unreadable OCR result', async () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    component.selectedFile = new File(['image'], 'ide.jpg', { type: 'image/jpeg' });
    spyOn(window, 'fetch').and.returnValue(Promise.resolve({
      ok: false, json: async () => ({ detail: { code: 'mime_signature_mismatch' } }),
    } as Response));

    await component.extract();

    expect(component.fileRejected).toBeTrue();
    expect(component.fileErrorCode).toBe('mime_signature_mismatch');
    expect(component.extractionFailed).toBeFalse();
    expect(component.showChoice).toBeTrue();
    expect(component.canSubmit).toBeFalse();
    expect(component.error).toContain('mudar só a extensão não converte');
  });

  it('asks for a retry or manual completion when OCR misses a key field', async () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    component.selectedFile = new File(['image'], 'sintetico.png', { type: 'image/png' });
    spyOn(window, 'fetch').and.returnValue(Promise.resolve({
      ok: true, json: async () => ({
        ...successPayload, fields: { ...successPayload.fields, cpf: null },
        warnings: ['cpf_ausente'],
      }),
    } as Response));

    await component.extract();

    expect(component.incompleteReading).toBeTrue();
    expect(component.showChoice).toBeTrue();
    expect(component.canConfirm).toBeFalse();
    component.startManualEntry();
    expect(component.draft.nome).toBe('PESSOA ÁUREA');
    expect(component.showChoice).toBeFalse();
  });

  it('offers the choice when OCR returns a low-confidence value', async () => {
    const component = TestBed.createComponent(AppComponent).componentInstance;
    component.selectedFile = new File(['image'], 'sintetico.png', { type: 'image/png' });
    spyOn(window, 'fetch').and.returnValue(Promise.resolve({
      ok: true, json: async () => ({ ...successPayload, warnings: ['nome_score_baixo'] }),
    } as Response));

    await component.extract();

    expect(component.incompleteReading).toBeFalse();
    expect(component.uncertainReading).toBeTrue();
    expect(component.showChoice).toBeTrue();
  });
});
