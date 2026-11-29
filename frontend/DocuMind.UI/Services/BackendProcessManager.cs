using System;
using System.Diagnostics;
using System.IO;
using System.Net.Http;
using System.Threading.Tasks;

namespace DocuMind.UI.Services;

public class BackendProcessManager : IDisposable
{
    private Process? _engineProcess;

    public async Task StartIfNeededAsync()
    {
        // No lanzar si ya está corriendo
        if (await IsPortOpenAsync())
            return;

        var baseDir = AppContext.BaseDirectory;
        var engineExe = Path.Combine(baseDir, "engine", "documind-engine.exe");

        if (!File.Exists(engineExe))
            return;

        var startInfo = new ProcessStartInfo
        {
            FileName = engineExe,
            WorkingDirectory = Path.Combine(baseDir, "engine"),
            UseShellExecute = false,
            CreateNoWindow = true,
            WindowStyle = ProcessWindowStyle.Hidden
        };

        _engineProcess = Process.Start(startInfo);

        for (int i = 0; i < 50; i++)
        {
            if (await IsPortOpenAsync())
                break;
            await Task.Delay(500);
        }
    }

    private static async Task<bool> IsPortOpenAsync()
    {
        try
        {
            using var client = new HttpClient { Timeout = TimeSpan.FromMilliseconds(500) };
            var res = await client.GetAsync("http://127.0.0.1:8000/api/v1/health");
            return res.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    public void Dispose()
    {
        try
        {
            if (_engineProcess is { HasExited: false })
            {
                _engineProcess.Kill(entireProcessTree: true);
                _engineProcess.Dispose();
            }
        }
        catch { }
    }
}