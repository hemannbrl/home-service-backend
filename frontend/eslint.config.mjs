import coreWebVitals from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";

// Next 16 removed `next lint`, so we run ESLint directly against the flat config.
// eslint-config-next 16 ships native flat-config arrays; spread the same two
// presets the old .eslintrc.json extended.
/** @type {import('eslint').Linter.Config[]} */
const config = [
  { ignores: [".next/**", "node_modules/**", "out/**", "build/**", "next-env.d.ts"] },
  ...coreWebVitals,
  ...typescript,
  {
    rules: {
      // New in the eslint-config-next 16 react-hooks preset. Our token-verification
      // pages intentionally setState inside a StrictMode-guarded one-shot effect
      // (see verify-email / magic / reset-password). Keep it visible as a warning
      // rather than failing CI; migrate these effects separately.
      "react-hooks/set-state-in-effect": "warn",
    },
  },
];

export default config;
