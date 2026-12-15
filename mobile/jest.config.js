export default {
  testEnvironment: 'node',
  transform: {
    '^.+\\.tsx?$': ['ts-jest', { tsconfig: '<rootDir>/tsconfig.json', diagnostics: false }],
  },
  moduleNameMapper: {
    '\\.(jpg|jpeg|png|webp|svg)$': '<rootDir>/tests/__mocks__/fileMock.js',
  },
};
