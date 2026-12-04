import { defineConfig } from 'vitest/config';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Eigene Konfiguration: die Wurzel-vitest.config.js (npm test) bleibt unverändert.
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');

export default defineConfig({
    root,
    test: {
        include: ['tests/design/**/*.test.mjs'],
        environment: 'node',
        globals: false,
        testTimeout: 30000,
    },
});
