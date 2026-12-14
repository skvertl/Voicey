use std::path::PathBuf;
use std::process::{Child, Command};
use std::sync::{Arc, Mutex};
use tauri::{
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    Manager, RunEvent, WindowEvent,
};

#[cfg(target_os = "windows")]
use std::os::windows::process::CommandExt;

struct BackendProcess(Mutex<Option<Child>>);

#[derive(Clone, Default)]
struct SetupStatus {
    running: bool,
    progress: u8,
    message: String,
    error: String,
    done: bool,
}

struct SetupState(Arc<Mutex<SetupStatus>>);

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

fn find_pythonw(base_dir: &PathBuf) -> Option<PathBuf> {
    if let Ok(env_py) = std::env::var("VOICEY_PYTHON") {
        let p = PathBuf::from(env_py);
        if p.exists() {
            return Some(p);
        }
    }
    let mut candidates = vec![
        base_dir.join(".venv").join("Scripts").join("pythonw.exe"),
        PathBuf::from(r"D:\Voicey\.venv\Scripts\pythonw.exe"),
        PathBuf::from(r"D:\Qwen3-TTS\.venv\Scripts\pythonw.exe"),
    ];
    if let Ok(local_app) = std::env::var("LOCALAPPDATA") {
        candidates.push(
            PathBuf::from(local_app)
                .join("Voicey")
                .join(".venv")
                .join("Scripts")
                .join("pythonw.exe"),
        );
    }
    for c in candidates {
        if c.exists() {
            return Some(c);
        }
    }
    None
}

fn spawn_backend(app: &tauri::AppHandle) -> Option<Child> {
    let (base_dir, script) = find_backend_script(app)?;
    let python_bin = find_pythonw(&base_dir).unwrap_or_else(|| PathBuf::from("pythonw.exe"));

    let mut cmd = Command::new(python_bin);
    cmd.arg(&script).arg("--headless").current_dir(&base_dir);
    #[cfg(target_os = "windows")]
    cmd.creation_flags(0x08000000); // CREATE_NO_WINDOW

    cmd.spawn().ok()
}

fn find_system_python() -> Option<(String, Vec<&'static str>)> {
    for (bin, args) in [("py", vec!["-3.12"]), ("py", vec!["-3"]), ("python", vec![])] {
        let mut cmd = Command::new(bin);
        for a in &args {
            cmd.arg(a);
        }
        cmd.arg("--version");
        #[cfg(target_os = "windows")]
        cmd.creation_flags(0x08000000);
        if let Ok(out) = cmd.output() {
            if out.status.success() {
                return Some((bin.to_string(), args));
            }
        }
    }
    None
}

#[tauri::command]
fn get_setup_status(state: tauri::State<SetupState>) -> serde_json::Value {
    let st = state.0.lock().unwrap().clone();
    serde_json::json!({
        "running": st.running,
        "progress": st.progress,
        "message": st.message,
        "error": st.error,
        "done": st.done,
    })
}

#[tauri::command]
fn start_auto_setup(app: tauri::AppHandle, state: tauri::State<SetupState>) -> bool {
    {
        let mut st = state.0.lock().unwrap();
        if st.running {
            return false;
        }
        st.running = true;
        st.progress = 5;
        st.message = "Checking Python...".to_string();
        st.error.clear();
        st.done = false;
    }

    let status_arc = state.0.clone();
    std::thread::spawn(move || {
        let update = |prog: u8, msg: &str| {
            let mut st = status_arc.lock().unwrap();
            st.progress = prog;
            st.message = msg.to_string();
        };

        let Some((base_dir, _)) = find_backend_script(&app) else {
            let mut st = status_arc.lock().unwrap();
            st.running = false;
            st.error = "Backend files not found".to_string();
            return;
        };

        let venv_dir = std::env::var("LOCALAPPDATA")
            .map(|p| PathBuf::from(p).join("Voicey").join(".venv"))
            .unwrap_or_else(|_| base_dir.join(".venv"));

        if !venv_dir.join("Scripts").join("pythonw.exe").exists() {
            let mut sys_py = find_system_python();
            if sys_py.is_none() {
                update(15, "Installing Python 3.12 via winget...");
                let mut w = Command::new("winget");
                w.args([
                    "install", "-e", "--id", "Python.Python.3.12",
                    "--accept-source-agreements", "--accept-package-agreements",
                ]);
                #[cfg(target_os = "windows")]
                w.creation_flags(0x08000000);
                let _ = w.status();
                sys_py = find_system_python();
            }

            let Some((py_bin, py_args)) = sys_py else {
                let mut st = status_arc.lock().unwrap();
                st.running = false;
                st.error = "Python 3.10-3.12 not found. Please install Python 3.12 and retry.".to_string();
                return;
            };

            update(30, "Creating virtual environment...");
            let mut vcmd = Command::new(&py_bin);
            for a in py_args {
                vcmd.arg(a);
            }
            vcmd.arg("-m").arg("venv").arg(&venv_dir);
            #[cfg(target_os = "windows")]
            vcmd.creation_flags(0x08000000);
            if !vcmd.status().map(|s| s.success()).unwrap_or(false) {
                let mut st = status_arc.lock().unwrap();
                st.running = false;
                st.error = "Failed to create Python virtual environment.".to_string();
                return;
            }
        }

        let pip_py = venv_dir.join("Scripts").join("python.exe");
        let req_file = base_dir.join("requirements.txt");
        if req_file.exists() {
            update(55, "Installing Voicey TTS dependencies (this may take a few minutes)...");
            let mut pcmd = Command::new(&pip_py);
            pcmd.args(["-m", "pip", "install", "--upgrade", "pip"]);
            #[cfg(target_os = "windows")]
            pcmd.creation_flags(0x08000000);
            let _ = pcmd.status();

            let mut icmd = Command::new(&pip_py);
            icmd.arg("-m").arg("pip").arg("install").arg("-r").arg(&req_file);
            #[cfg(target_os = "windows")]
            icmd.creation_flags(0x08000000);
            if !icmd.status().map(|s| s.success()).unwrap_or(false) {
                let mut st = status_arc.lock().unwrap();
                st.running = false;
                st.error = "Failed to install Python packages from requirements.txt.".to_string();
                return;
            }
        }

        update(92, "Starting Voicey TTS engine...");
        if let Some(child) = spawn_backend(&app) {
            if let Some(bp) = app.try_state::<BackendProcess>() {
                *bp.0.lock().unwrap() = Some(child);
            }
        }

        let mut st = status_arc.lock().unwrap();
        st.running = false;
        st.progress = 100;
        st.message = "Ready!".to_string();
        st.done = true;
    });

    true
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
        .manage(SetupState(Arc::new(Mutex::new(SetupStatus::default()))))
        .invoke_handler(tauri::generate_handler![get_setup_status, start_auto_setup])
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
