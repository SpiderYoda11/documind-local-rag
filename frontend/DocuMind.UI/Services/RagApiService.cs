using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Net.Http.Json;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;

namespace DocuMind.UI.Services;

public record SourceItem(
    [property: JsonPropertyName("text")] string Text,
    [property: JsonPropertyName("source")] string Source,
    [property: JsonPropertyName("chunk")] int Chunk
);

public record IndexResponse(
    [property: JsonPropertyName("indexed_chunks")] int IndexedChunks,
    [property: JsonPropertyName("total_chunks_in_db")] int TotalChunksInDb
);

public class RagApiService
{
    private readonly HttpClient _http;
    private const string BaseUrl = "http://localhost:8000/api/v1";

    public RagApiService()
    {
        _http = new HttpClient { Timeout = TimeSpan.FromMinutes(10) };
    }

    public async Task<bool> CheckHealthAsync()
    {
        try
        {
            var response = await _http.GetAsync($"{BaseUrl}/health");
            return response.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    public async Task<IndexResponse?> IndexDirectoryAsync(string directoryPath)
    {
        var payload = new { directory_path = directoryPath };
        var response = await _http.PostAsJsonAsync($"{BaseUrl}/index", payload);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync<IndexResponse>();
    }

    public async IAsyncEnumerable<(string Type, string Data, List<SourceItem>? Sources)> StreamChatAsync(
        string question,
        [EnumeratorCancellation] CancellationToken ct = default)
    {
        var payload = JsonSerializer.Serialize(new { question, top_k = 4 });
        using var request = new HttpRequestMessage(HttpMethod.Post, $"{BaseUrl}/chat")
        {
            Content = new StringContent(payload, Encoding.UTF8, "application/json")
        };

        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        response.EnsureSuccessStatusCode();

        await using var stream = await response.Content.ReadAsStreamAsync(ct);
        using var reader = new StreamReader(stream);

        while (await reader.ReadLineAsync(ct) is { } line)
        {
            if (string.IsNullOrWhiteSpace(line) || !line.StartsWith("data: "))
                continue;

            var jsonPart = line["data: ".Length..].Trim();
            if (jsonPart == "[DONE]")
                break;

            using var doc = JsonDocument.Parse(jsonPart);
            var root = doc.RootElement;
            var type = root.GetProperty("type").GetString() ?? "";

            if (type == "sources")
            {
                var sources = JsonSerializer.Deserialize<List<SourceItem>>(root.GetProperty("data").GetRawText());
                yield return ("sources", "", sources);
            }
            else if (type == "token")
            {
                var dataEl = root.GetProperty("data");
                string token = dataEl.ValueKind == JsonValueKind.String
                    ? dataEl.GetString() ?? ""
                    : dataEl.ToString();

                yield return ("token", token, null);
            }
        }
    }
}