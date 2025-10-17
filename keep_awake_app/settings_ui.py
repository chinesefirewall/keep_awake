import threading


def open_settings_window():
    import tkinter as tk
    from tkinter import ttk, messagebox
    from . import state
    from .settings import save_config, APP_NAME
    from .tray import update_run_on_login

    cfg = (state.cfg or {}).copy()

    root = tk.Tk()
    root.title(f"{APP_NAME} Settings")
    root.geometry("420x520")
    root.resizable(False, False)

    main = ttk.Frame(root, padding=10)
    main.pack(fill=tk.BOTH, expand=True)

    # Mode
    ttk.Label(main, text="Mode").grid(row=0, column=0, sticky='w')
    mode_var = tk.StringVar(value=cfg.get('mode', 'execution'))
    modes = [
        ("Execution (no input)", 'execution'),
        ("Nudge (simulate tiny input)", 'nudge'),
        ("Hybrid", 'hybrid'),
    ]
    for i, (label, value) in enumerate(modes):
        ttk.Radiobutton(main, text=label, variable=mode_var, value=value).grid(row=1+i, column=0, columnspan=2, sticky='w')

    row = 4
    # Interval seconds
    ttk.Label(main, text="Interval seconds").grid(row=row, column=0, sticky='w'); row += 1
    interval_var = tk.StringVar(value=str(cfg.get('interval_seconds', 30)))
    ttk.Entry(main, textvariable=interval_var, width=10).grid(row=row, column=0, sticky='w'); row += 1

    # Idle nudge seconds
    ttk.Label(main, text="Idle nudge seconds").grid(row=row, column=0, sticky='w'); row += 1
    idle_var = tk.StringVar(value=str(cfg.get('idle_nudge_seconds', 300)))
    ttk.Entry(main, textvariable=idle_var, width=10).grid(row=row, column=0, sticky='w'); row += 1

    # Nudge method
    ttk.Label(main, text="Nudge method").grid(row=row, column=0, sticky='w'); row += 1
    nudge_var = tk.StringVar(value=cfg.get('nudge_method', 'mouse'))
    ttk.Radiobutton(main, text="Mouse jitter", variable=nudge_var, value='mouse').grid(row=row, column=0, sticky='w'); row += 1
    ttk.Radiobutton(main, text="Shift key tap", variable=nudge_var, value='shift').grid(row=row, column=0, sticky='w'); row += 1

    # Random jitter pct
    ttk.Label(main, text="Random jitter % (±)").grid(row=row, column=0, sticky='w'); row += 1
    jitter_var = tk.StringVar(value=str(cfg.get('random_jitter_pct', 10)))
    ttk.Entry(main, textvariable=jitter_var, width=10).grid(row=row, column=0, sticky='w'); row += 1

    # Battery threshold
    ttk.Label(main, text="Disable nudges below battery %").grid(row=row, column=0, sticky='w'); row += 1
    batt_var = tk.StringVar(value=str(cfg.get('battery_disable_nudge_pct', 30)))
    ttk.Entry(main, textvariable=batt_var, width=10).grid(row=row, column=0, sticky='w'); row += 1

    # Whitelist / Blacklist
    ttk.Label(main, text="Whitelist foreground processes (comma-separated)").grid(row=row, column=0, sticky='w'); row += 1
    whitelist_var = tk.StringVar(value=", ".join(cfg.get('whitelist_foreground', []) or []))
    ttk.Entry(main, textvariable=whitelist_var, width=50).grid(row=row, column=0, sticky='w'); row += 1

    ttk.Label(main, text="Blacklist foreground processes (comma-separated)").grid(row=row, column=0, sticky='w'); row += 1
    blacklist_var = tk.StringVar(value=", ".join(cfg.get('blacklist_foreground', []) or []))
    ttk.Entry(main, textvariable=blacklist_var, width=50).grid(row=row, column=0, sticky='w'); row += 1

    # Checkboxes
    run_login_var = tk.BooleanVar(value=cfg.get('run_on_login', False))
    away_mode_var = tk.BooleanVar(value=cfg.get('send_away_mode_on_ac', True))
    ttk.Checkbutton(main, text="Run at login", variable=run_login_var).grid(row=row, column=0, sticky='w'); row += 1
    ttk.Checkbutton(main, text="Use Away Mode on AC power", variable=away_mode_var).grid(row=row, column=0, sticky='w'); row += 1

    # Info
    info = ttk.Label(main, text=(
        "Tip: Execution mode is safe and recommended. Nudge modes may simulate a tiny mouse move or Shift tap "
        "after idle to keep the PC awake."
    ), wraplength=380, foreground="#555")
    info.grid(row=row, column=0, pady=(8, 0), sticky='w'); row += 1

    # Buttons
    btns = ttk.Frame(main)
    btns.grid(row=row, column=0, pady=10, sticky='e'); row += 1

    def parse_list(s: str):
        return [x.strip() for x in (s or '').split(',') if x.strip()]

    def on_save():
        try:
            new_cfg = (state.cfg or {}).copy()
            new_cfg['mode'] = mode_var.get()
            new_cfg['interval_seconds'] = max(5, int(interval_var.get()))
            new_cfg['idle_nudge_seconds'] = max(10, int(idle_var.get()))
            new_cfg['nudge_method'] = nudge_var.get()
            new_cfg['random_jitter_pct'] = max(0, min(100, int(jitter_var.get())))
            new_cfg['battery_disable_nudge_pct'] = max(0, min(100, int(batt_var.get())))
            new_cfg['whitelist_foreground'] = parse_list(whitelist_var.get())
            new_cfg['blacklist_foreground'] = parse_list(blacklist_var.get())
            new_cfg['send_away_mode_on_ac'] = bool(away_mode_var.get())

            # Handle run on login via registry helper
            desired_run_login = bool(run_login_var.get())
            if desired_run_login != bool((state.cfg or {}).get('run_on_login', False)):
                update_run_on_login(desired_run_login)
            new_cfg['run_on_login'] = desired_run_login

            # If switching into a nudge mode, confirm first
            if new_cfg['mode'] in ('nudge', 'hybrid') and (state.cfg or {}).get('mode') != new_cfg['mode']:
                if not messagebox.askokcancel(
                    "Enable nudges?",
                    "You're enabling a mode that may simulate a tiny input when idle to keep the PC awake. Proceed?",
                    icon='info', default='cancel'
                ):
                    return

            state.cfg = new_cfg
            save_config(state.cfg)
            messagebox.showinfo("Saved", "Settings saved.")
            root.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")

    def on_cancel():
        root.destroy()

    ttk.Button(btns, text="Save", command=on_save).pack(side=tk.RIGHT, padx=(0, 8))
    ttk.Button(btns, text="Cancel", command=on_cancel).pack(side=tk.RIGHT)

    # Center the window on screen
    root.update_idletasks()
    w = root.winfo_width(); h = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")

    root.mainloop()
