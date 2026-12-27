import { build } from 'esbuild'
import { mkdir, writeFile, readFile, readdir } from 'node:fs/promises'
import { createServer } from 'node:http'
import { watch } from 'node:fs'

async function licenses(inputs) {
  const roots = new Set(['src/ui'])
  for (const path of Object.keys(inputs)) {
    const name = path.match(/^node_modules\/(?:@[^/]+\/)?[^/]+/)
    if (name) roots.add(name[0])
  }
  const copies = await Promise.all(
    [...roots].map(async (root) => {
      const paths = (await readdir(root)).filter((f) => /license(\.(md|txt))?$/i.test(f))
      return Promise.all(
        paths.map(async (file) => root + '/' + file + '\n' + (await readFile(root + '/' + file, 'utf8'))),
      )
    }),
  )
  return copies.flat().join('\n\n').replaceAll('--', '- -')
}

async function bundle() {
  const { outputFiles, metafile } = await build({
    entryPoints: ['src/main.jsx'],
    bundle: true,
    write: false,
    outdir: 'dist',
    jsx: 'automatic',
    loader: { '.woff2': 'dataurl', '.module.css': 'local-css' },
    minify: true,
    define: { 'process.env.NODE_ENV': '"production"' },
    legalComments: 'inline',
    target: 'es2020',
    metafile: true,
  })
  const source = (ext) => outputFiles.find((f) => f.path.endsWith(ext)).text
  const html =
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#f5f7fc"><title>Saathi</title><style>' +
    source('.css') +
    '</style></head><body><div id="root"></div><script>' +
    source('.js').replace(/<\/script/gi, '<\\/script') +
    '</script></body></html>'
  await mkdir('dist', { recursive: true })
  const notices = await licenses(metafile.inputs)
  await writeFile('dist/index.html', html + '\n<!--\n' + notices + '\n-->')
  return html
}

await bundle()
if (process.argv.includes('--serve')) {
  const port = Number(process.env.PORT || 4173)
  let debounce
  watch('src', { recursive: true }, () => {
    clearTimeout(debounce)
    debounce = setTimeout(() => bundle().catch(console.error), 150)
  })
  createServer(async (req, res) => {
    if (req.url === '/favicon.ico') {
      res.writeHead(204).end()
      return
    }
    if (!['/', '/index.html'].includes(req.url.split('?')[0])) {
      res.writeHead(404).end()
      return
    }
    try {
      const page = await readFile('dist/index.html')
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' })
      res.end(page)
    } catch (e) {
      res.writeHead(500, { 'Content-Type': 'text/plain' }).end(String(e))
    }
  }).listen(port, '127.0.0.1', () => console.log('Saathi ready at http://127.0.0.1:' + port))
}
