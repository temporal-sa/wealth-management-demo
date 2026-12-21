// The rules every framework shares: the session in a workflow ID, the open-account task queue, dollar amounts, the
// claim check's settings, and the data store's files.
using WealthManagement.Common;

namespace WealthManagement.Tests;

public class CommonTests
{
#pragma warning disable OPENAI001
    [Fact]
    public void EveryCallTurnsReasoningOffUnlessItSetsItsOwn()
    {
        static OpenAI.Chat.ChatCompletionOptions Raw(Microsoft.Extensions.AI.ChatOptions options) =>
            (OpenAI.Chat.ChatCompletionOptions)options.RawRepresentationFactory!(null!)!;

        Assert.Equal(ReasoningOffChatClient.None, Raw(ReasoningOffChatClient.WithReasoningOff(null)).ReasoningEffortLevel);

        var own = new Microsoft.Extensions.AI.ChatOptions
        {
            Temperature = 0.2f,
            RawRepresentationFactory = _ => new OpenAI.Chat.ChatCompletionOptions { ReasoningEffortLevel = OpenAI.Chat.ChatReasoningEffortLevel.Low },
        };
        var result = ReasoningOffChatClient.WithReasoningOff(own);
        Assert.Equal(OpenAI.Chat.ChatReasoningEffortLevel.Low, Raw(result).ReasoningEffortLevel);
        Assert.Equal(0.2f, result.Temperature);
    }
#pragma warning restore OPENAI001

    [Fact]
    public void TheOpenAiModelIsOpenAiModelOrTheDefault()
    {
        var saved = Environment.GetEnvironmentVariable("OPENAI_MODEL");
        try
        {
            Assert.Equal("gpt-5.6-sol", OpenAiModel.Default);
            Environment.SetEnvironmentVariable("OPENAI_MODEL", null);
            Assert.Equal("gpt-5.6-sol", OpenAiModel.FromEnvironment());
            Environment.SetEnvironmentVariable("OPENAI_MODEL", "  ");
            Assert.Equal("gpt-5.6-sol", OpenAiModel.FromEnvironment());
            Environment.SetEnvironmentVariable("OPENAI_MODEL", "gpt-6-luna");
            Assert.Equal("gpt-6-luna", OpenAiModel.FromEnvironment());
        }
        finally
        {
            Environment.SetEnvironmentVariable("OPENAI_MODEL", saved);
        }
    }

    [Fact]
    public void RecordsTheWorkerModelAsTheJsonTheApiReads()
    {
        var value = System.Text.Json.JsonSerializer.Deserialize<Dictionary<string, string>>(WorkerInfo.Value("gpt-5.6-sol"));
        Assert.Equal(new Dictionary<string, string> { ["model"] = "gpt-5.6-sol" }, value);
    }

    [Fact]
    public void ARedisFailureDoesNotStopTheWorker()
    {
        WorkerInfo.PublishModel(() => throw new StackExchange.Redis.RedisConnectionException(
            StackExchange.Redis.ConnectionFailureType.UnableToConnect, "no Redis"), "MAF-Supervisor", "gpt-5.6-sol");
    }

    [Fact]
    public void FindsTheSessionInAChatOrAccountOpeningWorkflowId()
    {
        var session = new string('a', 32);
        Assert.Equal(session, Session.FromWorkflowId($"maf-temporal-agent-session-{session}-chat-0123456789abcdef"));
        Assert.Equal(session, Session.FromWorkflowId($"OpenAccount-maf-temporal-agent-session-{session}-chat-0123456789abcdef-123-Vacation-1"));
        Assert.Equal(Session.Default, Session.FromWorkflowId("some-other-workflow"));
        Assert.Equal(Session.Default, Session.FromWorkflowId(null));
    }

    [Fact]
    public void PicksTheOpenAccountTaskQueue()
    {
        Assert.Equal("MAF-Supervisor", TaskQueues.OpenAccount("MAF-Supervisor", null));
        Assert.Equal("MAF-Supervisor", TaskQueues.OpenAccount("MAF-Supervisor", " "));
        Assert.Equal("MAF-Supervisor-open-account", TaskQueues.OpenAccount("MAF-Supervisor", "Java"));
        Assert.Equal("elsewhere", TaskQueues.OpenAccount("MAF-Supervisor", "elsewhere"));
    }

    [Fact]
    public void FormatsDollarAmounts()
    {
        Assert.Equal("$1,234.50", Money.Format(1234.5));
        Assert.Equal("-$300,000.00", Money.Format(-300_000));
        Assert.Equal(2.35, Money.Round2(2.345));
    }

    [Fact]
    public void ReadsTheClaimCheckSettings()
    {
        Assert.True(ClaimCheckSetting.Enabled("Yes"));
        Assert.False(ClaimCheckSetting.Enabled("off"));
        Assert.Equal(ClaimCheckCodec.DefaultTtlSeconds, ClaimCheckCodec.TtlSeconds(null));
        Assert.Equal(60, ClaimCheckCodec.TtlSeconds("60"));
        Assert.Equal(0, ClaimCheckCodec.TtlSeconds("-5"));
    }

    [Fact]
    public void KeepsTheDataFilesFormatAndMovesMoneyOnlyOncePerTransfer()
    {
        var dir = TestWorker.FreshDataDir();
        var store = new DataStore(dir);
        var added = store.AddBeneficiary(new NewBeneficiary("123", "Jim", "Doe", "Brother"));
        Assert.StartsWith("b-", added.BeneficiaryId);
        Assert.Contains("\n    \"123\": [", File.ReadAllText(Path.Combine(dir, "beneficiaries.json")));
        // No byte-order mark: Python's json, which every Python framework reads the files with, refuses one
        Assert.Equal((byte)'{', File.ReadAllBytes(Path.Combine(dir, "beneficiaries.json"))[0]);
        var first = store.Debit("123", 100, "t-1");
        var again = store.Debit("123", 100, "t-1");
        Assert.Equal(first, again);
        Assert.Throws<InsufficientFundsException>(() => store.Debit("123", 10_000_000, "t-2"));
        Assert.Equal("Client information successfully updated", store.UpdateClient("123", new Dictionary<string, string> { ["phone"] = "555" }));
        Assert.Equal("555", store.GetClient("123")!.Phone);
    }
}
