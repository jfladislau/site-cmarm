# ACERVO DOS MECÂNICOS DE ARMAMENTO

Site estático (HTML + CSS, com um pouco de JavaScript opcional) criado para hospedar e disponibilizar conteúdo técnico: manuais, apostilas, procedimentos, normas, catálogos, diagramas e tabelas sobre armamento leve.

## Estrutura do projeto

```
site-cmarm/
├── index.html                 Página inicial
├── acervo.html                Listagem com busca e filtros
├── sobre.html                 Apresentação e política de uso
├── contato.html               Canais de contato e formulário
├── 404.html                   Página de erro
├── assets/
│   ├── css/style.css          Estilos do site
│   ├── js/main.js             Menu, filtros, contato e animações
│   └── img/emblema.svg        Logotipo / favicon
├── acervo/
│   ├── exemplo-documento.pdf  PDF de demonstração (substituir)
│   └── LEIA-ME.txt            Instruções rápidas para publicar arquivos
└── README.md
```

O site não depende de frameworks, fontes externas ou conexão com serviços. Basta abrir `index.html` no navegador ou publicar a pasta em qualquer hospedagem estática.

## Como visualizar localmente

Abra `index.html` diretamente no navegador. Para testar com um servidor local (recomendado, pois simula melhor a hospedagem):

```bash
python3 -m http.server 8000
```

Depois acesse `http://localhost:8000`.

## Como publicar

O site é composto apenas por arquivos estáticos. Algumas opções gratuitas:

- **GitHub Pages:** envie a pasta para um repositório, acesse *Settings → Pages* e selecione a branch e a pasta raiz.
- **Netlify:** arraste a pasta do projeto em [app.netlify.com/drop](https://app.netlify.com/drop).
- **Cloudflare Pages / Vercel:** conecte o repositório e mantenha o diretório de saída como a raiz do projeto.
- **Hospedagem tradicional:** envie os arquivos por FTP para a pasta pública (`public_html`, `www` etc.).

O arquivo `404.html` é reconhecido automaticamente pelo GitHub Pages, Netlify e Cloudflare Pages.

## Como adicionar um documento

1. Coloque o arquivo PDF na pasta `acervo/`.
2. Abra `acervo.html` e duplique um bloco `<article class="card doc-card" ...>`.
3. Ajuste:
   - `data-categoria`: `manuais`, `apostilas`, `procedimentos`, `normas`, `catalogos` ou `diagramas-tabelas`;
   - o selo (`badge-manual`, `badge-apostila`, `badge-procedimento`, `badge-norma`, `badge-catalogo`, `badge-diagrama`);
   - ano, título, descrição, tags, tamanho e o `href` do download.
4. Se quiser destacar o documento na página inicial, atualize a lista de “Últimas incorporações” em `index.html`.
5. Confira os números exibidos nos cards de categoria e no topo da página inicial. As contagens dos filtros em `acervo.html` são recalculadas automaticamente pelo JavaScript, mas os textos fixos da página inicial não.

> O arquivo `acervo/exemplo-documento.pdf` é apenas uma demonstração. Substitua os links que apontam para ele pelos arquivos reais.

### Categorias disponíveis

| Filtro (`data-categoria`) | Nome exibido |
|---|---|
| `manuais` | Manuais técnicos |
| `apostilas` | Apostilas e estudos |
| `procedimentos` | Procedimentos |
| `normas` | Normas e legislação |
| `catalogos` | Catálogos e peças |
| `diagramas-tabelas` | Diagramas e tabelas |

## Personalização

- **Cores, fontes e espaçamentos:** variáveis no início de `assets/css/style.css` (`:root`).
- **Título e descrição:** tags `<title>` e `<meta name="description">` de cada página.
- **Logotipo:** substitua `assets/img/emblema.svg` mantendo o mesmo nome, ou atualize as referências nos HTMLs.
- **E-mail de contato:** troque `acervo@exemplo.com` em todos os arquivos (`index.html`, `acervo.html`, `sobre.html`, `contato.html`, `404.html`, `assets/js/main.js` e no atributo `data-email` do formulário).
- **Números da página inicial:** atualize os valores em `.hero-stats` e nos cards `.cat-count`.

### Formulário de contato

O formulário atual monta um e-mail (`mailto:`) e abre o aplicativo de e-mail do visitante. Para receber mensagens diretamente pelo navegador, conecte um serviço como [Formspree](https://formspree.io/) ou [Getform](https://getform.io/):

1. Crie o formulário no serviço e copie o endpoint.
2. Em `contato.html`, altere o `action` do `<form>` para o endpoint e use `method="post"`.
3. Remova o atributo `data-form-contato` (ou ajuste o JavaScript) para que o envio nativo funcione.

## Antes de publicar — checklist

- [ ] Substituir o PDF de exemplo e os títulos/descrições fictícios.
- [ ] Atualizar contagens de documentos e categorias.
- [ ] Trocar o e-mail de contato.
- [ ] Revisar a política de uso em `sobre.html` conforme a realidade do projeto.
- [ ] Garantir que os materiais publicados podem ser divulgados (direitos autorais, autorização e ausência de restrição de acesso).
- [ ] Testar o site no celular e no desktop.
- [ ] Conferir se todos os links de download abrem corretamente.

## Aviso

Este é um projeto independente, sem vínculo com instituições militares, órgãos públicos ou fabricantes. O conteúdo deve ter finalidade técnica e educacional, respeitar direitos autorais e não incluir documentos sigilosos ou de circulação restrita.
