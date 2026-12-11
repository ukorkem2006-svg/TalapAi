import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';

const directory = new URL('./', import.meta.url);
const read = (path, encoding) => readFile(new URL(path, directory), encoding);
const contentTypes = {
  css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8',
  png: 'image/png', svg: 'image/svg+xml', txt: 'text/plain; charset=utf-8',
  jpg: 'image/jpeg', jpeg: 'image/jpeg',
};
const assets = {};
async function addAssets(prefix = '') {
  const entries = await readdir(new URL(`assets/${prefix}`, directory), {withFileTypes: true});
  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
    const name = prefix + entry.name;
    if (entry.isDirectory()) {
      await addAssets(`${name}/`);
      continue;
    }
    const type = contentTypes[name.split('.').at(-1)];
    if (!type) throw new Error(`Unsupported public asset: ${name}`);
    assets[`/static/${name}`] = {type, data: (await read(`assets/${name}`)).toString('base64')};
  }
}
await addAssets();

const data = JSON.parse(await read('snapshot.json', 'utf8'));
const source = await read('worker.mjs', 'utf8');
await mkdir(new URL('dist/server/', directory), {recursive: true});
await writeFile(new URL('dist/server/index.js', directory),
  `const SITE = ${JSON.stringify(data)};\nconst ASSETS = ${JSON.stringify(assets)};\n${source}`);
