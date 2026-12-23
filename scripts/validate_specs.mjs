// Checks every UrbanSpec in examples/specs/ against the schema packaged with pyautark.
// Usage: node scripts/validate_specs.mjs   (or: npm run validate:specs)
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import Ajv from 'ajv';

const root = join(import.meta.dirname, '..');
const specFolder = join(root, 'examples', 'specs');
const readJson = (path) => JSON.parse(readFileSync(path, 'utf8'));

const validate = new Ajv({ strict: false, allErrors: true }).compile(readJson(join(root, 'python', 'pyautark', 'static', 'urbanspec.json')));
const specFiles = readdirSync(specFolder).filter((name) => name.endsWith('.json')).sort();

let invalidCount = 0;
for (const name of specFiles) {
    if (validate(readJson(join(specFolder, name)))) {
        console.log(`${name} valid`);
        continue;
    }
    invalidCount += 1;
    console.error(`${name} invalid`);
    for (const error of validate.errors) console.error(`  ${error.instancePath || '/'} ${error.message}`);
}
if (specFiles.length === 0) {
    console.error(`no specs in ${specFolder}`);
    process.exit(1);
}
process.exit(invalidCount ? 1 : 0);
