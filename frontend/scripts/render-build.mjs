import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const backendHost = process.env.BACKEND_URL?.trim();
if (!backendHost) {
  throw new Error('BACKEND_URL must be set to the Render API host.');
}

const backendUrl = new URL(
  /^https?:\/\//i.test(backendHost) ? backendHost : `https://${backendHost}`,
);
if (
  backendUrl.protocol !== 'https:' ||
  !backendUrl.hostname ||
  backendUrl.username ||
  backendUrl.password ||
  backendUrl.pathname !== '/' ||
  backendUrl.search ||
  backendUrl.hash
) {
  throw new Error('BACKEND_URL must be an HTTPS host without a path or credentials.');
}

const scriptDirectory = dirname(fileURLToPath(import.meta.url));
const outputDirectory = resolve(scriptDirectory, '../.render');
await mkdir(outputDirectory, { recursive: true });
await writeFile(
  resolve(outputDirectory, 'environment.ts'),
  `export const environment = {
  production: true,
  apiBaseUrl: ${JSON.stringify(backendUrl.origin)},
};
`,
);
