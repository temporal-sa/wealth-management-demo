// The model every agent uses: OPENAI_MODEL, or the default when it's unset or empty (oai_lib/config.ts).
import assert from 'assert';
import { DEFAULT_OPENAI_MODEL, loadWorkerConfig } from '../oai_lib/config';

describe('the OpenAI model', () => {
  it('defaults to gpt-5.6-sol', () => {
    assert.strictEqual(DEFAULT_OPENAI_MODEL, 'gpt-5.6-sol');
    assert.strictEqual(loadWorkerConfig({}).model, 'gpt-5.6-sol');
  });

  it('is OPENAI_MODEL when set', () => {
    assert.strictEqual(loadWorkerConfig({ OPENAI_MODEL: 'gpt-6-luna' }).model, 'gpt-6-luna');
  });

  it('falls back to the default when OPENAI_MODEL is empty or blank', () => {
    assert.strictEqual(loadWorkerConfig({ OPENAI_MODEL: '' }).model, DEFAULT_OPENAI_MODEL);
    assert.strictEqual(loadWorkerConfig({ OPENAI_MODEL: '  ' }).model, DEFAULT_OPENAI_MODEL);
  });
});
