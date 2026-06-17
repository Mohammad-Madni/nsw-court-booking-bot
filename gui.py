import ssl_fix  # noqa: F401 — must run before urllib / requests / chromedriver

import queue

import tkinter as tk

from datetime import datetime

from tkinter import messagebox, scrolledtext, ttk



from bot_runner import ANY_SLOT_LABEL, TIME_SLOTS, BookingSession, load_settings, save_settings





class CourtBookingApp(tk.Tk):

    def __init__(self):

        super().__init__()

        self.title('Court Booking Bot')

        self.geometry('820x780')

        self.minsize(760, 680)



        self.columnconfigure(0, weight=1)

        self.rowconfigure(0, weight=1)



        self.log_queue: queue.Queue[str] = queue.Queue()

        self.session = BookingSession(on_log=self.log_queue.put)



        self._build_ui()

        self._load_credentials()

        self.session.restore_schedule()

        self._update_schedule_label()

        self.after(200, self._drain_log_queue)

        self.after(1000, self._tick_countdown)



    def _build_ui(self) -> None:

        main = ttk.Frame(self, padding=10)

        main.grid(row=0, column=0, sticky='nsew')

        main.columnconfigure(0, weight=1)

        main.rowconfigure(3, weight=1)



        top = ttk.Frame(main)

        top.grid(row=0, column=0, sticky='ew', pady=(0, 8))

        top.columnconfigure(0, weight=1)

        top.columnconfigure(1, weight=1)



        creds = ttk.LabelFrame(top, text='Credentials', padding=8)

        creds.grid(row=0, column=0, sticky='nsew', padx=(0, 6))

        creds.columnconfigure(1, weight=1)



        ttk.Label(creds, text='Username').grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=3)

        self.username_var = tk.StringVar()

        ttk.Entry(creds, textvariable=self.username_var).grid(row=0, column=1, sticky=tk.EW, pady=3)



        ttk.Label(creds, text='Password').grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=3)

        self.password_var = tk.StringVar()

        ttk.Entry(creds, textvariable=self.password_var, show='*').grid(row=1, column=1, sticky=tk.EW, pady=3)



        booking = ttk.LabelFrame(top, text='Booking Options', padding=8)

        booking.grid(row=0, column=1, sticky='nsew', padx=(6, 0))

        booking.columnconfigure(1, weight=1)



        ttk.Label(booking, text='Court No.').grid(row=0, column=0, sticky=tk.W, padx=(0, 8), pady=3)

        self.court_var = tk.StringVar(value='2')

        ttk.Spinbox(booking, from_=1, to=20, textvariable=self.court_var, width=8).grid(

            row=0, column=1, sticky=tk.W, pady=3

        )



        ttk.Label(booking, text='Time Slot').grid(row=1, column=0, sticky=tk.W, padx=(0, 8), pady=3)

        self.slot_display_to_id = {

            f'{label} (id {slot_id})': slot_id

            for slot_id, label in sorted(TIME_SLOTS.items())

        }

        self.slot_var = tk.StringVar()

        self.slot_combo = ttk.Combobox(

            booking,

            textvariable=self.slot_var,

            values=[ANY_SLOT_LABEL] + list(self.slot_display_to_id.keys()),

            state='readonly',

            width=32,

        )

        self.slot_combo.grid(row=1, column=1, sticky=tk.EW, pady=3)



        ttk.Label(

            booking,

            text='Choose "Any available slot" to book the first open time on that court.',

            foreground='#555555',

            wraplength=320,

        ).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(4, 0))

        browser_row = ttk.Frame(booking)
        browser_row.grid(row=3, column=0, columnspan=2, sticky=tk.W, pady=(8, 0))
        ttk.Label(browser_row, text='Browser').pack(side=tk.LEFT, padx=(0, 8))
        self.browser_mode_var = tk.StringVar(value='headful')
        ttk.Radiobutton(
            browser_row, text='Headful (show browser)', variable=self.browser_mode_var, value='headful',
        ).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(
            browser_row, text='Headless (hide browser)', variable=self.browser_mode_var, value='headless',
        ).pack(side=tk.LEFT)

        mid = ttk.Frame(main)

        mid.grid(row=1, column=0, sticky='ew', pady=(0, 8))

        mid.columnconfigure(0, weight=1)

        mid.columnconfigure(1, weight=1)



        controls = ttk.LabelFrame(mid, text='Start Bot', padding=8)

        controls.grid(row=0, column=0, sticky='nsew', padx=(0, 6))



        btn_row = ttk.Frame(controls)

        btn_row.pack(fill=tk.X)

        ttk.Button(btn_row, text='Start Now', command=self._start_now).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(btn_row, text='Stop', command=self._stop_bot).pack(side=tk.LEFT)

        ttk.Button(btn_row, text='Save Settings', command=self._save_credentials).pack(side=tk.LEFT, padx=(16, 0))



        schedule = ttk.LabelFrame(mid, text='Schedule Start', padding=8)

        schedule.grid(row=0, column=1, sticky='nsew', padx=(6, 0))



        sched_grid = ttk.Frame(schedule)

        sched_grid.pack(fill=tk.X)



        ttk.Label(sched_grid, text='Date').grid(row=0, column=0, sticky=tk.W, padx=(0, 6))

        self.date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))

        ttk.Entry(sched_grid, textvariable=self.date_var, width=12).grid(row=0, column=1, padx=(0, 12))



        ttk.Label(sched_grid, text='Time').grid(row=0, column=2, sticky=tk.W, padx=(0, 6))

        self.time_var = tk.StringVar(value='20:00')

        ttk.Entry(sched_grid, textvariable=self.time_var, width=6).grid(row=0, column=3, padx=(0, 12))



        ttk.Label(sched_grid, text='Retry (s)').grid(row=0, column=4, sticky=tk.W, padx=(0, 6))

        self.retry_var = tk.StringVar(value='2')

        ttk.Entry(sched_grid, textvariable=self.retry_var, width=4).grid(row=0, column=5, padx=(0, 12))



        ttk.Label(sched_grid, text='Monitor (min)').grid(row=0, column=6, sticky=tk.W, padx=(0, 6))

        self.monitor_var = tk.StringVar(value='5')

        ttk.Entry(sched_grid, textvariable=self.monitor_var, width=4).grid(row=0, column=7)



        sched_btns = ttk.Frame(schedule)

        sched_btns.pack(fill=tk.X, pady=(8, 0))

        ttk.Button(sched_btns, text='Set Schedule', command=self._set_schedule).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(sched_btns, text='Clear Schedule', command=self._clear_schedule).pack(side=tk.LEFT)



        status = ttk.Frame(main)

        status.grid(row=2, column=0, sticky='ew', pady=(0, 6))

        self.schedule_label = ttk.Label(status, text='No schedule set', foreground='#555555')

        self.schedule_label.pack(anchor=tk.W)

        self.countdown_label = ttk.Label(status, text='', foreground='#0066aa')

        self.countdown_label.pack(anchor=tk.W)



        log_frame = ttk.LabelFrame(main, text='Activity Log', padding=8)

        log_frame.grid(row=3, column=0, sticky='nsew')

        log_frame.columnconfigure(0, weight=1)

        log_frame.rowconfigure(0, weight=1)



        self.log_text = scrolledtext.ScrolledText(

            log_frame,

            height=18,

            state=tk.DISABLED,

            wrap=tk.WORD,

            font=('Consolas', 9),

        )

        self.log_text.grid(row=0, column=0, sticky='nsew')



        ttk.Label(

            main,

            text='Booking date = today + 5 days. Chrome required. Login once; API polled for up to 5 min.',

            foreground='#666666',

        ).grid(row=4, column=0, sticky='ew', pady=(6, 0))



    def _load_credentials(self) -> None:

        settings = load_settings()

        self.username_var.set(settings.get('username', ''))

        self.password_var.set(settings.get('password', ''))

        self.retry_var.set(str(settings.get('retry_interval_seconds', 2)))

        self.monitor_var.set(str(settings.get('monitor_duration_minutes', 5)))

        self.court_var.set(str(settings.get('court_id', 2)))

        self._set_slot_combo(settings)

        if settings.get('headless', False):
            self.browser_mode_var.set('headless')
        else:
            self.browser_mode_var.set('headful')



    def _set_slot_combo(self, settings: dict) -> None:

        if settings.get('book_any_slot', False):

            self.slot_var.set(ANY_SLOT_LABEL)

            return



        time_slot_id = settings.get('time_slot_id', 1230)

        for display, slot_id in self.slot_display_to_id.items():

            if slot_id == time_slot_id:

                self.slot_var.set(display)

                return

        self.slot_var.set(ANY_SLOT_LABEL)



    def _selected_slot_settings(self) -> tuple[bool, int]:

        display = self.slot_var.get()

        if display == ANY_SLOT_LABEL:

            return True, int(load_settings().get('time_slot_id', 1230))

        return False, self.slot_display_to_id.get(display, 1230)



    def _save_credentials(self) -> None:

        settings = load_settings()

        book_any_slot, time_slot_id = self._selected_slot_settings()



        settings['username'] = self.username_var.get().strip()

        settings['password'] = self.password_var.get()

        settings['retry_interval_seconds'] = self._parse_positive_int(self.retry_var.get(), 2)

        settings['monitor_duration_minutes'] = self._parse_positive_int(self.monitor_var.get(), 5)

        settings['court_id'] = self._parse_positive_int(self.court_var.get(), 2)

        settings['book_any_slot'] = book_any_slot

        settings['time_slot_id'] = time_slot_id

        settings['target_days_ahead'] = 5

        settings['headless'] = self.browser_mode_var.get() == 'headless'

        save_settings(settings)

        self._append_log('Settings saved to settings.json.')



    def _parse_positive_int(self, value: str, default: int) -> int:

        try:

            parsed = int(value)

            return parsed if parsed > 0 else default

        except ValueError:

            return default



    def _parse_schedule_datetime(self) -> datetime:

        date_part = self.date_var.get().strip()

        time_part = self.time_var.get().strip()



        try:

            run_at = datetime.strptime(f'{date_part} {time_part}', '%Y-%m-%d %H:%M')

        except ValueError as exc:

            raise ValueError('Use date YYYY-MM-DD and time HH:MM (24-hour).') from exc



        return run_at



    def _start_now(self) -> None:

        self._save_credentials()

        if self.session.start_now():

            self._append_log('Bot started.')



    def _stop_bot(self) -> None:

        self.session.stop()



    def _set_schedule(self) -> None:

        try:

            self._save_credentials()

            run_at = self._parse_schedule_datetime()

            self.session.schedule(run_at)

            self._update_schedule_label()

        except ValueError as exc:

            messagebox.showerror('Invalid schedule', str(exc))



    def _clear_schedule(self) -> None:

        self.session.clear_schedule()

        self._update_schedule_label()

        self.countdown_label.config(text='')



    def _update_schedule_label(self) -> None:

        scheduled = self.session.scheduled_start

        if scheduled:

            self.schedule_label.config(

                text=f'Scheduled start: {scheduled.strftime("%B %d, %Y at %I:%M %p")}'

            )

        else:

            self.schedule_label.config(text='No schedule set')



    def _tick_countdown(self) -> None:

        scheduled = self.session.scheduled_start

        if scheduled and scheduled > datetime.now() and not self.session.is_running:

            remaining = scheduled - datetime.now()

            total_seconds = int(remaining.total_seconds())

            hours, remainder = divmod(total_seconds, 3600)

            minutes, seconds = divmod(remainder, 60)

            self.countdown_label.config(

                text=f'Starts in {hours:02d}:{minutes:02d}:{seconds:02d}'

            )

        elif scheduled and scheduled <= datetime.now() and self.session.is_running:

            self.countdown_label.config(text='Scheduled start triggered — bot is running.')

        elif not scheduled:

            self.countdown_label.config(text='')



        self.after(1000, self._tick_countdown)



    def _drain_log_queue(self) -> None:

        while True:

            try:

                message = self.log_queue.get_nowait()

            except queue.Empty:

                break

            self._append_log(message)

        self.after(200, self._drain_log_queue)



    def _append_log(self, message: str) -> None:

        self.log_text.config(state=tk.NORMAL)

        self.log_text.insert(tk.END, message + '\n')

        self.log_text.see(tk.END)

        self.log_text.config(state=tk.DISABLED)



    def on_close(self) -> None:

        if self.session.is_running:

            if not messagebox.askyesno(

                'Quit',

                'The bot is still running. Stop it and quit?',

            ):

                return

            self.session.stop()

        self.destroy()





def main() -> None:

    app = CourtBookingApp()

    app.protocol('WM_DELETE_WINDOW', app.on_close)

    app.mainloop()





if __name__ == '__main__':

    main()

