#!/usr/bin/env node
/**
 * Fail if src/ imports a package that is not in package.json
 * and not present under node_modules.
 * npm hoists nested deps so those imports work. pnpm does not.
 */
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const srcRoot = join(root, 'src');
const pkg = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
const declared = new Set([
	...Object.keys(pkg.dependencies ?? {}),
	...Object.keys(pkg.devDependencies ?? {})
]);

const STATIC_RE = /(?:^|\n)\s*(?:import|export)[\s{][^;\n]*?\sfrom\s+['"]([^'"]+)['"]/g;
const DYNAMIC_RE = /(?<![.\w$])import\s*\(\s*['"]([^'"]+)['"]\s*\)/g;
const VALID_PKG = /^(?:@[a-z0-9-~][a-z0-9-._~]*\/)?[a-z0-9-~][a-z0-9-._~]*$/;
const SKIP = new Set(['svelte', 'micropip']);

function walk(dir, out = []) {
	for (const name of readdirSync(dir)) {
		if (name === 'node_modules' || name.startsWith('.')) continue;
		const p = join(dir, name);
		if (statSync(p).isDirectory()) walk(p, out);
		else if (/\.(ts|js|svelte|mts|cts)$/.test(name)) out.push(p);
	}
	return out;
}

function packageName(spec) {
	if (!spec || spec.startsWith('.') || spec.startsWith('/') || spec.startsWith('$')) return null;
	if (spec.startsWith('virtual:') || spec.startsWith('node:')) return null;
	if (spec.startsWith('@')) {
		const parts = spec.split('/');
		if (parts.length < 2) return null;
		return `${parts[0]}/${parts[1]}`;
	}
	return spec.split('/')[0];
}

const imported = new Map();
function add(spec, file) {
	const name = packageName(spec);
	if (!name || SKIP.has(name) || !VALID_PKG.test(name)) return;
	if (!imported.has(name)) imported.set(name, new Set());
	imported.get(name).add(file.slice(root.length + 1));
}

for (const file of walk(srcRoot)) {
	const text = readFileSync(file, 'utf8');
	for (const match of text.matchAll(STATIC_RE)) add(match[1], file);
	for (const match of text.matchAll(DYNAMIC_RE)) add(match[1], file);
}

const missingDeclared = [...imported.keys()].filter((name) => !declared.has(name)).sort();
const missingOnDisk = [...imported.keys()].filter((name) => {
	return !existsSync(join(root, 'node_modules', ...name.split('/')));
}).sort();

const report = {
	imported: imported.size,
	missingFromPackageJson: missingDeclared,
	missingFromNodeModules: missingOnDisk
};

console.log(JSON.stringify(report, null, 2));
if (missingDeclared.length || missingOnDisk.length) {
	console.error('\nUndeclared or missing frontend packages:');
	for (const name of new Set([...missingDeclared, ...missingOnDisk])) {
		const files = [...(imported.get(name) ?? [])].slice(0, 5).join(', ');
		console.error(`  ${name}  (${files})`);
	}
	process.exit(1);
}
