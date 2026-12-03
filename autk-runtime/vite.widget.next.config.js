// Until autk-grammar publishes its `next` branch (the grammar on autk 5), the widget is built against a local checkout of
// it: AUTK_GRAMMAR_NEXT is that checkout, built with `make build` and with @urban-toolkit/autk-*@5.0.0-rc.1 installed. The
// grammar's autk packages and the packaged schema (urbanspec.json) come from that checkout. Once the grammar is on npm, `npm run build` builds the widget again.
import { existsSync } from 'fs';
import { resolve } from 'path';
import { mergeConfig } from 'vite';
import { widgetConfig } from './vite.widget.config.js';

const checkout = process.env.AUTK_GRAMMAR_NEXT;
if (!checkout) throw new Error('Set AUTK_GRAMMAR_NEXT to a checkout of autk-grammar\'s next branch, built with make build.');
const grammar = resolve(checkout, 'adapters/autk/dist/autk-grammar.js');
const schema = resolve(checkout, 'adapters/autk/build/autk-grammar-schema.json');
for (const built of [grammar, schema])
  if (!existsSync(built)) throw new Error(`No built grammar at ${built}: run make build in ${checkout}.`);

export default mergeConfig(widgetConfig(schema), {
  resolve: { alias: { '@urban-toolkit/autk-grammar': grammar } },
  server: { fs: { allow: [resolve(checkout)] } },
});
