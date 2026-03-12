/** @type {import('jest').Config} */
module.exports = {
  testEnvironment: "node",
  transform: {},
  extensionsToTreatAsEsm: [".ts"],
  moduleNameMapper: {
    "^@/(.*)$": "<rootDir>/src/$1",
  },
  testMatch: ["**/__tests__/unit/**/*.test.ts"],
  collectCoverageFrom: [
    "src/lib/**/*.ts",
    "src/types/**/*.ts",
    "!src/**/*.d.ts",
  ],
};
