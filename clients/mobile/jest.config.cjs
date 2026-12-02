/** @type {import('jest').Config} */
module.exports = {
  testEnvironment: "node",
  transform: {
    "^.+\\.tsx?$": [
      "ts-jest",
      {
        tsconfig: "<rootDir>/tsconfig.json",
      },
    ],
  },
  moduleNameMapper: {
    "^react-native$": "<rootDir>/__tests__/mocks/react-native.ts",
    "^react-native-reanimated$": "<rootDir>/__tests__/mocks/react-native-reanimated.ts",
    "^react-native-svg$": "<rootDir>/__tests__/mocks/react-native-svg.ts",
    "^react-native-webview$": "<rootDir>/__tests__/mocks/react-native-webview.ts",
  },
  testMatch: ["**/__tests__/**/*.test.ts", "**/__tests__/**/*.test.tsx"],
  clearMocks: true,
};
