# Atualização semanal do site da Nale

Roteiro seguido pela atualização automática (toda quarta de manhã) e por quem for atualizar à mão.
O site mostra o catálogo do app **Controle de Vendas** da Nalanda. Os dados vêm só de lá: não se inventa
preço, cor, tamanho, estoque, medida nem informação de modelo.

## Onde fica cada coisa

| O quê | Onde |
|---|---|
| Site publicado no Netlify | pasta `site/` deste repositório (o Netlify publica sozinho a cada envio para `main`) |
| Site no link do Claude | https://claude.ai/artifact/68t13rYHE6LExpidMV9psq (mesma página, formato do Claude, gerada em `build/artifact.html`) |
| App de onde vêm os produtos | https://claude.ai/artifact/LFfMmGqqr6WT4BCvLSPWM6 (banco de dados, coleção `products`) |
| Ferramenta de atualização | `ferramentas/sincronizar.py` |
| Fotos já usadas e cor de cada foto | `ferramentas/catalogo-config.json` |

## Passo a passo

1. **Exportar os produtos do app** (somente leitura, nunca alterar o app):
   ler a coleção `products` do app com `out_dir` numa pasta temporária, por exemplo `/tmp/nale/produtos`.
   Os arquivos ficam em `/tmp/nale/produtos/products/*.json`.
2. **Rodar a sincronização:**
   `python3 ferramentas/sincronizar.py --produtos /tmp/nale/produtos/products --fotos-novas /tmp/nale/fotos`
3. **Se aparecer `fotos_faltando`:** baixar cada foto pelo id (leitura de arquivo do app, um id por vez,
   para a pasta `/tmp/nale/fotos`; o arquivo fica `<id>.jpg`) e rodar o passo 2 de novo.
4. **Se `mudancas` vier vazio:** não há nada para publicar. Parar e avisar "sem mudanças".
5. **Testar:** `node ferramentas/testar.js` precisa terminar com `"ok": true`.
   Se falhar, não publicar nada; avisar o que falhou.
6. **Enviar para o GitHub:** commit em `main` com o resumo das mudanças. O Netlify publica sozinho.
7. **Atualizar o link do Claude:** primeiro ler o artifact do site (https://claude.ai/artifact/68t13rYHE6LExpidMV9psq);
   depois publicar `build/artifact.html` nesse mesmo `url`, mandando em `files` cada foto de `fotos_novas`
   (ex.: `{"img/conjunto-bali.jpg": "site/img/conjunto-bali.jpg"}`).
   Se o artifact tiver mudanças feitas por outra pessoa, juntar as mudanças antes de publicar, nunca sobrescrever.
8. **Resumo final em português:** peças novas, preços, estoque que mudou, produtos sem foto que ficaram de fora
   (`sem_foto_fora_do_site`), peças ocultas pela Nalanda (`ocultos_pela_nalanda`) e cores sem tom definido (`cores_sem_tom_definido`, que aparecem cinza no site).

## Regras

- Nunca escrever no banco de dados do app. Ele é da Nalanda.
- Produto sem foto não entra no site até ganhar uma foto.
- Produto marcado como oculto na aba "Site" do app (`ocultoSite`) não entra no site. Ao desmarcar, volta com tudo como estava (nada é apagado).
- A cor de cada foto vem do app (campo de cor da foto). Se a foto não tiver cor no app, vale o que está em
  `cor_das_fotos` no `catalogo-config.json` (preenchido só quando a cor era óbvia na foto).
- Não colocar dados de clientes neste repositório.
