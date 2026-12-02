import { readFileSync, writeFileSync, statSync } from 'node:fs';
import { dirname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

// Metadata diambil dari berkas asli yang tersimpan; skrip ini tidak pernah mengubah gambar.
const directory = resolve(dirname(fileURLToPath(import.meta.url)), '../public/assets/casa');
const plan = JSON.parse(readFileSync(resolve(directory, 'prompts.json'), 'utf8'));
const icons = JSON.parse(readFileSync(resolve(directory, 'icons.json'), 'utf8'));
const ids = new Set();
const paths = new Set();

// Ubah path aset relatif menjadi path absolut dan tolak path di luar folder aset.
function assetFile(src) {
  const absolute = resolve(directory, src);
  if (!absolute.startsWith(directory + sep)) throw new Error(`Path outside asset folder: ${src}`);
  return absolute;
}

const raster = plan.assets.map(({ prompt: _prompt, ...asset }) => {
  const file = readFileSync(assetFile(asset.src));
  if (!file.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])) ||
      file.toString('ascii', 12, 16) !== 'IHDR') {
    throw new Error(`Invalid PNG: ${asset.src}`);
  }
  const width = file.readUInt32BE(16);
  const height = file.readUInt32BE(20);
  if (!width || !height) throw new Error(`Empty image: ${asset.src}`);
  if (asset.transparent && ![4, 6].includes(file[25])) {
    throw new Error(`Expected PNG alpha channel: ${asset.src}`);
  }
  return { ...asset, width, height, format: 'png', source: 'imagegen', bytes: file.length };
});

const assets = [...raster, ...icons].map((asset) => {
  if (ids.has(asset.id) || paths.has(asset.src)) throw new Error(`Duplicate asset: ${asset.id}`);
  ids.add(asset.id);
  paths.add(asset.src);
  const bytes = statSync(assetFile(asset.src)).size;
  if (bytes === 0) throw new Error(`Empty asset file: ${asset.src}`);
  return { ...asset, bytes };
});

const manifest = {
  version: 1,
  name: 'CASA-AI Visual Asset Pack',
  palette: { teal: '#00AFA0', ink: '#0F2B2A', lime: '#C1D72E', mint: '#D6F0EC', paper: '#FFFFFF' },
  assets,
};
const json = JSON.stringify(manifest, null, 2);
writeFileSync(resolve(directory, 'manifest.json'), json + '\n');
// Skrip klasik eksternal tetap jalan saat gallery.html dibuka lewat file://.
writeFileSync(resolve(directory, 'manifest.js'), `window.CASA_ASSETS = ${json};\n`);
const counts = Object.fromEntries([...new Set(assets.map((a) => a.category))].map((category) =>
  [category, assets.filter((asset) => asset.category === category).length]));
console.log(JSON.stringify({ total: assets.length, categories: counts,
  megabytes: Number((assets.reduce((sum, asset) => sum + asset.bytes, 0) / 1024 / 1024).toFixed(2)) }, null, 2));
