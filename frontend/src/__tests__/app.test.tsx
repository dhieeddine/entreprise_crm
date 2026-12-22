import { describe, expect, it } from 'vitest';
import { extractErrorMessage } from '../services/api';

describe('API helpers', () => {
  it('retourne un message par défaut sur erreur inconnue', () => {
    expect(extractErrorMessage(new Error('boom'), 'Erreur test')).toBe('Erreur test');
  });
});
