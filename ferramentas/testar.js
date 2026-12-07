// Teste rápido do site depois de uma atualização: abre site/index.html num celular Android simulado
// e confere erros de JavaScript, fotos quebradas, filtros, sacola e link do WhatsApp.
// Uso: node ferramentas/testar.js   (precisa do Playwright com Chromium)
const { chromium, devices } = require('playwright');
const path = require('path');
(async () => {
  const site = 'file://' + path.resolve(__dirname, '..', 'site', 'index.html');
  const b = await chromium.launch();
  const p = await (await b.newContext({ ...devices['Pixel 7'], reducedMotion: 'reduce' })).newPage();
  const erros = [];
  p.on('pageerror', e => erros.push(e.message));
  await p.goto(site, { waitUntil: 'networkidle' });
  await p.addStyleTag({ content: 'html{scroll-behavior:auto!important}' });
  await p.evaluate(async () => { document.querySelectorAll('img').forEach(i => i.loading = 'eager'); await new Promise(r => setTimeout(r, 1500)); });
  const r = await p.evaluate(() => {
    const quebradas = [...document.images].filter(i => i.getAttribute('src') && i.complete && i.naturalWidth === 0).map(i => i.getAttribute('src'));
    const precos = [...document.querySelectorAll('.price')].map(e => e.textContent.trim());
    return {
      produtos: PRODUTOS.length, cards: document.querySelectorAll('.card').length, quebradas,
      precosFora: precos.filter(t => !/^R\$\s\d{1,3}(\.\d{3})*,\d{2}$/.test(t)),
      rolagemLateral: document.documentElement.scrollWidth > innerWidth,
      estoque: document.querySelector('#stockNote').textContent
    };
  });
  // compra: primeira peça disponível com cor e tamanho
  const id = '#' + await p.getAttribute('#grid .card', 'id');   // o card é redesenhado a cada toque: sempre buscar de novo
  if (await p.$(id + ' .sw')) await p.click(id + ' .sw');
  if (await p.$(id + ' .sz:not([disabled])')) await p.click(id + ' .sz:not([disabled])');
  await p.click(id + ' [data-add]');
  await p.click('#openBag'); await p.fill('#cNome', 'Teste');
  const wa = await p.getAttribute('#waGo', 'href');
  const msg = decodeURIComponent(wa.split('text=')[1] || '');
  const ok = !erros.length && !r.quebradas.length && !r.precosFora.length && !r.rolagemLateral && r.cards === r.produtos &&
    wa.startsWith('https://wa.me/5569993424181?text=') && /Pedido Nale/.test(msg) && !/\p{Extended_Pictographic}/u.test(msg);
  console.log(JSON.stringify({ ok, ...r, errosJS: erros, sacola: await p.textContent('#bagCount') }, null, 1));
  await b.close();
  process.exit(ok ? 0 : 1);
})();
