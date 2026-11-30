import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';
import path from 'node:path';

const fixturePath = path.resolve(process.cwd(), '..', 'tests', 'fixtures', 'synthetic',
  'ajuste', 'doc-001.png');
const unreadableResult = {
  schema_version: '1.0', document_type: 'unknown',
  fields: { nome: null, cpf: null, rg: null, data_nascimento: null,
    filiacao: [], numero_registro_cnh: null },
  evidence: {}, raw_candidates: {},
  warnings: ['nome_ausente', 'cpf_ausente', 'rg_ausente', 'data_nascimento_ausente',
    'filiacao_ausente', 'tipo_nao_confirmado'],
  requires_human_review: true,
  image: { width: 1600, height: 1000, transformations: [] }, processing_ms: 1000,
};

test('envia fixture sintética pelo navegador e exige confirmação humana', async ({ page }) => {
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles(fixturePath);
  await expect(page.getByAltText('Prévia da imagem escolhida')).toBeVisible();
  await page.getByRole('button', { name: /Analisar imagem/ }).click();

  await expect(page.getByRole('heading', { name: 'Revise os campos' })).toBeVisible({ timeout: 210_000 });
  await expect(page.getByRole('textbox', { name: 'CPF' })).toHaveValue('900.000.001-75');
  await expect(page.getByRole('textbox', { name: 'Nome' })).toHaveValue('PESSOA FICTÍCIA ÁUREA 01');
  await expect(page.getByRole('button', { name: /Confirmar revisão/ })).toBeDisabled();
  await page.screenshot({ path: 'test-results/review-desktop.png', fullPage: true });

  await page.getByRole('textbox', { name: 'Nome' }).fill('PESSOA FICTÍCIA CORRIGIDA');
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: /Confirmar revisão/ }).click();
  await expect(page.getByText('Revisão confirmada nesta sessão.')).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Baixar JSON revisado' }).click();
  const saved = await download;
  expect(saved.suggestedFilename()).toBe('copilotoocr-revisado.json');
  const reviewed = JSON.parse(await readFile(await saved.path(), 'utf8'));
  expect(reviewed.fields.nome).toBe('PESSOA FICTÍCIA CORRIGIDA');
  expect(reviewed.human_review.confirmed).toBe(true);
});

test('mostra erro para arquivo não suportado sem chamar OCR', async ({ page }) => {
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles({
    name: 'invalido.txt', mimeType: 'text/plain', buffer: Buffer.from('x'),
  });
  await expect(page.getByRole('alert')).toContainText('JPEG ou PNG');
  await expect(page.getByRole('button', { name: /Analisar imagem/ })).toBeDisabled();
});

test('explica arquivo JPEG declarado com conteúdo PNG e permite escolher outro', async ({ page }) => {
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles({
    name: 'ide.jpg', mimeType: 'image/jpeg', buffer: await readFile(fixturePath),
  });
  await expect(page.getByAltText('Prévia da imagem escolhida')).toBeVisible();
  await page.getByRole('button', { name: /Analisar imagem/ }).click();
  await expect(page.getByRole('heading', { name: 'Arquivo recusado' })).toBeVisible();
  await page.screenshot({ path: 'test-results/file-rejected.png', fullPage: true });
  await expect(page.getByRole('alert')).toContainText('mudar só a extensão não converte');
  await expect(page.getByRole('button', { name: /Analisar imagem/ })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Preencher manualmente' })).toBeVisible();

  await page.locator('input[type="file"]').setInputFiles(fixturePath);
  await expect(page.getByRole('heading', { name: 'Os campos aparecerão aqui' })).toBeVisible();
  await expect(page.getByRole('button', { name: /Analisar imagem/ })).toBeEnabled();
});

test('oferece preenchimento manual quando a foto não rende campos', async ({ page }) => {
  await page.route('**/api/v1/documents/extract?side=front', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify(unreadableResult),
  }));
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles(fixturePath);
  await page.getByRole('button', { name: /Analisar imagem/ }).click();
  await expect(page.getByRole('heading', { name: 'Não foi possível ler os dados' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Reenviar foto' })).toBeVisible();
  await page.screenshot({ path: 'test-results/manual-choice.png', fullPage: true });
  await page.getByRole('button', { name: 'Preencher manualmente' }).click();
  await expect(page.getByRole('heading', { name: 'Preencha os dados' })).toBeVisible();
  await page.screenshot({ path: 'test-results/manual-form.png', fullPage: true });
  await expect(page.getByRole('button', { name: /Confirmar revisão/ })).toBeDisabled();
  await page.getByRole('textbox', { name: 'Nome' }).fill('PESSOA DIGITADA');
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: /Confirmar revisão/ }).click();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Baixar JSON revisado' }).click();
  const reviewed = JSON.parse(await readFile(await (await download).path(), 'utf8'));
  expect(reviewed.entry_mode).toBe('manual');
  expect(reviewed.validation_status).toBe('not_validated');
  expect(reviewed.fields.nome).toBe('PESSOA DIGITADA');
  expect(reviewed.review_schema_version).toBe('1.0');
  expect(reviewed.schema_version).toBeUndefined();
  expect(reviewed.ocr_result.warnings).toContain('nome_ausente');
});

test('oferece escolha para leitura de baixa confiança mesmo com campos presentes', async ({ page }) => {
  await page.route('**/api/v1/documents/extract?side=front', route => route.fulfill({
    status: 200, contentType: 'application/json',
    body: JSON.stringify({ ...unreadableResult,
      fields: { nome: 'PESSOA FICTÍCIA', cpf: '900.000.001-75', rg: 'FIC-001',
        data_nascimento: '1990-05-15', filiacao: ['PESSOA MÃE'], numero_registro_cnh: null },
      warnings: ['nome_score_baixo'] }),
  }));
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles(fixturePath);
  await page.getByRole('button', { name: /Analisar imagem/ }).click();
  await expect(page.getByRole('heading', { name: 'Leitura incerta' })).toBeVisible();
  await page.getByRole('button', { name: 'Preencher manualmente' }).click();
  await expect(page.getByRole('textbox', { name: 'Nome' })).toHaveValue('PESSOA FICTÍCIA');
});

test('permite escolher outra foto após leitura incompleta', async ({ page }) => {
  await page.route('**/api/v1/documents/extract?side=front', route => route.fulfill({
    status: 200, contentType: 'application/json',
    body: JSON.stringify({ ...unreadableResult,
      fields: { ...unreadableResult.fields, nome: 'PESSOA FICTÍCIA' },
      warnings: ['cpf_ausente'] }),
  }));
  await page.goto('/');
  await page.locator('input[type="file"]').setInputFiles(fixturePath);
  await page.getByRole('button', { name: /Analisar imagem/ }).click();
  await expect(page.getByRole('heading', { name: 'Leitura incompleta' })).toBeVisible();
  const chooser = page.waitForEvent('filechooser');
  await page.getByRole('button', { name: 'Reenviar foto' }).click();
  await (await chooser).setFiles(path.resolve(process.cwd(), '..', 'tests', 'fixtures',
    'synthetic', 'ajuste', 'doc-002.png'));
  await expect(page.getByText('doc-002.png')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Os campos aparecerão aqui' })).toBeVisible();
});

test('mantém upload visível em viewport móvel', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Escolher imagem para OCR' })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  expect(overflow).toBe(false);
  await page.screenshot({ path: 'test-results/mobile.png', fullPage: true });
});
