use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::Mutex;
use tauri::{
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    Manager, RunEvent, WindowEvent,
};

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

struct BackendProcess(Mutex<Option<Child>>);

fn find_backend_script(app: &tauri::AppHandle) -> Option<(PathBuf, PathBuf)> {
    // 1. Installed resource directory
    if let Ok(res_dir) = app.path().resource_dir() {
        let script = res_dir.join("backend").join("app.py");
        if script.exists() {
            return Some((res_dir, script));
        }
    }
    // 2. Development / portable folder next to executable
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            for candidate in [dir.to_path_buf(), dir.join(".."), dir.join("..").join("..")] {
                let script = candidate.join("backend").join("app.py");
                if script.exists() {
                    return Some((candidate, script));
                }
            }
        }
    }
    None
}

fn find_pythonw(base_dir: &PathBuf) -> PathBuf {
    if let Ok(env_py) = std::env::var("VOICEY_PYTHON") {
        let p = PathBuf::from(env_py);
        if p.exists() {
            return p;
        }
    }
    let candidates = [
        base_dir.join(".venv").join("Scripts").join("pythonw.exe"),
        PathBuf::from(r"D:\Voicey\.venv\Scripts\pythonw.exe"),
        PathBuf::from(r"D:\Qwen3-TTS\.venv\Scripts\pythonw.exe"),
    ];
    for c in candidates {
        if c.exists() {
            return c;
        }
    }
    PathBuf::from("pythonw.exe")
}

fn spawn_backend(app: &tauri::AppHandle) -> Option<Child> {
    let (base_dir, script) = find_backend_script(app)?;
    let python_bin = find_pythonw(&base_dir);

    let mut cmd = Command::new(python_bin);
    cmd.arg(&script).arg("--headless").current_dir(&base_dir);
    #[cfg(target_os = "windows")]
    cmd.creation_flags(0x08000000); // CREATE_NO_WINDOW

    cmd.spawn().ok()
}

fn toggle_main_window(app: &tauri::AppHandle) {
    if let Some(win) = app.get_webview_window("main") {
        let visible = win.is_visible().unwrap_or(false);
        let minimized = win.is_minimized().unwrap_or(false);
        if visible && !minimized {
            let _ = win.hide();
        } else {
            let _ = win.show();
            let _ = win.unminimize();
            let _ = win.set_focus();
        }
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if let Some(win) = app.get_webview_window("main") {
                let _ = win.show();
                let _ = win.unminimize();
                let _ = win.set_focus();
            }
        }))
        .setup(|app| {
            let child = spawn_backend(app.handle());
            app.manage(BackendProcess(Mutex::new(child)));

            let toggle_item =
                MenuItem::with_id(app, "toggle", "Show / Hide Voicey", true, None::<&str>)?;
            let quit_item = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&toggle_item, &quit_item])?;

            let mut tray_builder = TrayIconBuilder::new()
                .menu(&menu)
                .tooltip("Voicey")
                .show_menu_on_left_click(false)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "toggle" => toggle_main_window(app),
                    "quit" => {
                        app.exit(0);
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        toggle_main_window(tray.app_handle());
                    }
                });

            if let Some(icon) = app.default_window_icon().cloned() {
                tray_builder = tray_builder.icon(icon);
            }
            tray_builder.build(app)?;

            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                let _ = window.hide();
                api.prevent_close();
            }
        })
        .build(tauri::generate_context!())
        .expect("error while building Voicey");

    app.run(|app_handle, event| {
        if let RunEvent::Exit = event {
            if let Some(state) = app_handle.try_state::<BackendProcess>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(ref mut child) = *guard {
                        let _ = child.kill();
                    }
                }
            }
        }
    });
}
