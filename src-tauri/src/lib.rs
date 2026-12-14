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
    let mut dirs: Vec<PathBuf> = Vec::new();
    if let Ok(res_dir) = app.path().resource_dir() {
        dirs.push(res_dir.clone());
        dirs.push(res_dir.join("_up_"));
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            dirs.push(dir.to_path_buf());
            dirs.push(dir.join("_up_"));
            dirs.push(dir.join(".."));
            dirs.push(dir.join("..").join(".."));
        }
    }
    dirs.push(PathBuf::from(r"D:\Voicey"));

    for base in dirs {
        let script = base.join("backend").join("app.py");
        if script.exists() {
            return Some((base, script));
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

            // Poll backend speaking state to show/hide floating mini-overlay
            let overlay_handle = app.handle().clone();
            std::thread::spawn(move || {
                use std::io::{Read, Write};
                use std::net::{SocketAddr, TcpStream};
                use std::time::Duration;
                let addr: SocketAddr = "127.0.0.1:47833".parse().unwrap();
                let mut was_speaking = false;
                loop {
                    std::thread::sleep(Duration::from_millis(350));
                    let mut speaking = false;
                    if let Ok(mut stream) = TcpStream::connect_timeout(&addr, Duration::from_millis(200)) {
                        let _ = stream.set_read_timeout(Some(Duration::from_millis(250)));
                        if stream.write_all(b"GET /api/status HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n").is_ok() {
                            let mut buf = String::new();
                            let _ = stream.read_to_string(&mut buf);
                            if buf.contains("\"speaking\":true") {
                                speaking = true;
                            }
                        }
                    }
                    if speaking != was_speaking {
                        was_speaking = speaking;
                        if let Some(ov) = overlay_handle.get_webview_window("overlay") {
                            if speaking {
                                if let Ok(Some(mon)) = ov.primary_monitor() {
                                    let size = mon.size();
                                    let scale = mon.scale_factor();
                                    let x = ((size.width as f64 / scale) - 270.0) / 2.0;
                                    let y = (size.height as f64 / scale) - 96.0;
                                    let _ = ov.set_position(tauri::Position::Logical(tauri::LogicalPosition::new(x, y)));
                                }
                                let _ = ov.show();
                            } else {
                                let _ = ov.hide();
                            }
                        }
                    }
                }
            });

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
