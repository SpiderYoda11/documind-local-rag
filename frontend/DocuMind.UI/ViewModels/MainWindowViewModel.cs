using System;
using System.Collections.ObjectModel;
using System.Threading.Tasks;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DocuMind.UI.Services;

namespace DocuMind.UI.ViewModels;

public partial class ChatMessage : ObservableObject
{
    public string Role { get; init; } = "";
    [ObservableProperty] private string _content = "";
    public bool IsUser => Role.Equals("Usuario", StringComparison.OrdinalIgnoreCase) || Role.Equals("User", StringComparison.OrdinalIgnoreCase);
}

public partial class MainWindowViewModel : ViewModelBase
{
    private readonly RagApiService _apiService = new();

    [ObservableProperty] private string _workspacePath = "";
    [ObservableProperty] private string _statusText = "Comprobando conexión con el motor...";
    [ObservableProperty] private bool _isBusy;
    [ObservableProperty] private string _currentQuestion = "";

    public ObservableCollection<ChatMessage> Messages { get; } = new();
    public ObservableCollection<SourceItem> CurrentSources { get; } = new();

    public MainWindowViewModel()
    {
        _ = RefreshHealthAsync();
    }

    [RelayCommand]
    private async Task RefreshHealthAsync()
    {
        var ok = await _apiService.CheckHealthAsync();
        StatusText = ok
            ? "Motor RAG y LM Studio conectados (Local)"
            : "Motor desconectado (inicia uvicorn en puerto 8000)";
    }

    public async Task IndexFolderAsync(string folderPath)
    {
        WorkspacePath = folderPath;
        IsBusy = true;
        StatusText = "Indexando archivos y generando embeddings...";

        try
        {
            var result = await _apiService.IndexDirectoryAsync(folderPath);
            if (result != null)
            {
                StatusText = $"Listo: +{result.IndexedChunks} nuevos | Total en índice: {result.TotalChunksInDb}";
            }
        }
        catch (Exception ex)
        {
            StatusText = $"Error al indexar: {ex.Message}";
        }
        finally
        {
            IsBusy = false;
        }
    }

    [RelayCommand]
    private async Task SendQuestionAsync()
    {
        if (string.IsNullOrWhiteSpace(CurrentQuestion) || IsBusy)
            return;

        var question = CurrentQuestion.Trim();
        CurrentQuestion = "";
        IsBusy = true;
        CurrentSources.Clear();

        Messages.Add(new ChatMessage { Role = "Usuario", Content = question });
        var assistantMsg = new ChatMessage { Role = "DocuMind", Content = "" };
        Messages.Add(assistantMsg);

        try
        {
            await foreach (var (type, data, sources) in _apiService.StreamChatAsync(question))
            {
                if (type == "sources" && sources != null)
                {
                    foreach (var src in sources)
                        CurrentSources.Add(src);
                }
                else if (type == "token")
                {
                    assistantMsg.Content += data;
                }
            }
        }
        catch (Exception ex)
        {
            assistantMsg.Content += $"\n[Error de comunicación: {ex.Message}]";
        }
        finally
        {
            IsBusy = false;
        }
    }
}