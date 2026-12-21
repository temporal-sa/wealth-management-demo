using Microsoft.Extensions.AI;
using ChatCompletionOptions = OpenAI.Chat.ChatCompletionOptions;
using ChatReasoningEffortLevel = OpenAI.Chat.ChatReasoningEffortLevel;

namespace WealthManagement.Common;

/**
 * Turns reasoning off on every call. On the Chat Completions API, OpenAI's reasoning models (gpt-5.6-sol, gpt-6-luna)
 * refuse function tools unless reasoning_effort is "none", and every agent here uses tools. Microsoft.Extensions.AI
 * builds the OpenAI request from RawRepresentationFactory's options, so reasoning_effort goes there, unless the call
 * already brings its own.
 */
// ChatReasoningEffortLevel is marked experimental (OPENAI001) in this OpenAI SDK, though reasoning_effort is a stable API field
#pragma warning disable OPENAI001
public sealed class ReasoningOffChatClient(IChatClient inner) : DelegatingChatClient(inner)
{
    public static readonly ChatReasoningEffortLevel None = new("none");

    public static ChatOptions WithReasoningOff(ChatOptions? options)
    {
        var result = options?.Clone() ?? new ChatOptions();
        var factory = result.RawRepresentationFactory;
        result.RawRepresentationFactory = client =>
        {
            var raw = factory?.Invoke(client) as ChatCompletionOptions ?? new ChatCompletionOptions();
            raw.ReasoningEffortLevel ??= None;
            return raw;
        };
        return result;
    }

    public override Task<ChatResponse> GetResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, CancellationToken cancellationToken = default) =>
        base.GetResponseAsync(messages, WithReasoningOff(options), cancellationToken);

    public override IAsyncEnumerable<ChatResponseUpdate> GetStreamingResponseAsync(IEnumerable<ChatMessage> messages, ChatOptions? options = null, CancellationToken cancellationToken = default) =>
        base.GetStreamingResponseAsync(messages, WithReasoningOff(options), cancellationToken);
}
#pragma warning restore OPENAI001
