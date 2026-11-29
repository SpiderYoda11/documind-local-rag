using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using DocuMind.UI.Services;
using DocuMind.UI.ViewModels;
using DocuMind.UI.Views;

namespace DocuMind.UI;

public partial class App : Application
{
    private readonly BackendProcessManager _backendManager = new();

    public override void Initialize()
    {
        AvaloniaXamlLoader.Load(this);
    }

    public override async void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
        {
            var vm = new MainWindowViewModel();
            desktop.MainWindow = new MainWindow { DataContext = vm };

            desktop.Exit += (_, _) => _backendManager.Dispose();

            await _backendManager.StartIfNeededAsync();
            await vm.RefreshHealthCommand.ExecuteAsync(null);
        }

        base.OnFrameworkInitializationCompleted();
    }
}