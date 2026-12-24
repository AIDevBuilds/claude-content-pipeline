// Runs the template once a second with the `measure` prop and prints what it logs. Called by check_short.py.
//   node measure.mjs <props.json> <publicDir> [browser]
import {bundle} from '@remotion/bundler';
import {renderFrames, selectComposition} from '@remotion/renderer';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const [propsFile, publicDir, browser] = process.argv.slice(2);
const inputProps = {...JSON.parse(fs.readFileSync(propsFile, 'utf8')), audio: null, measure: true};
const entryPoint = path.join(path.dirname(fileURLToPath(import.meta.url)), '../src/index.ts');
const out = fs.mkdtempSync(path.join(os.tmpdir(), 'short-measure-'));
const common = {inputProps, browserExecutable: browser || null, logLevel: 'error'};
try {
  const serveUrl = await bundle({entryPoint, publicDir, outDir: path.join(out, 'bundle')});
  const composition = await selectComposition({serveUrl, id: 'Short', ...common});
  await renderFrames({
    composition, serveUrl, ...common, outputDir: null, imageFormat: 'jpeg', everyNthFrame: composition.fps,
    onStart: () => undefined, onFrameUpdate: () => undefined, onFrameBuffer: () => undefined,
    onBrowserLog: ({text}) => { if (text.startsWith('MEASURE ')) console.log(text.slice(8)); },
  });
} finally {
  fs.rmSync(out, {recursive: true, force: true});
}
