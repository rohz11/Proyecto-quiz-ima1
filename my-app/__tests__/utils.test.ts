/**
 * Unit tests for my-app/utils/index.ts — getInitials function.
 */

// Mock expo-image-picker before the module under test imports it
jest.mock('expo-image-picker', () => ({
  requestMediaLibraryPermissionsAsync: jest.fn(),
  launchImageLibraryAsync: jest.fn(),
  MediaTypeOptions: { Images: 'Images' },
}));

import { getInitials } from '@/utils/index';

describe('getInitials', () => {
  it('returns first letters of name and lastName uppercased', () => {
    expect(getInitials('juan', 'perez')).toBe('JP');
  });

  it('handles already-uppercased input', () => {
    expect(getInitials('Ana', 'Lopez')).toBe('AL');
  });

  it('returns single initial when only name is provided', () => {
    expect(getInitials('carlos')).toBe('C');
  });

  it('returns single initial when only lastName is provided', () => {
    expect(getInitials(undefined, 'martinez')).toBe('M');
  });

  it('returns fallback emoji when both are undefined', () => {
    expect(getInitials()).toBe('\u{1F464}');
  });

  it('returns fallback emoji when both are empty strings', () => {
    expect(getInitials('', '')).toBe('\u{1F464}');
  });

  it('uses only first character of each part', () => {
    expect(getInitials('María', 'González')).toBe('MG');
  });
});
