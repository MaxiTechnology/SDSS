"""Private desktop connection dialog; no credentials are printed or logged."""
import queue
import threading
import argparse
from getpass import GetPassWarning, getpass
import os
import sys
import warnings

from cloudflare_ai import AIConnectionError, MODEL, generate, settings, verify_and_save


def terminal(check):
    try:
        if check:
            generate(settings(),[{'role':'user','content':'Reply with OK only. Connection check.'}],max_tokens=8)
            print('Cloudflare inference verified with', MODEL)
            return
        if not sys.stdin.isatty():
            raise SystemExit('Use an interactive terminal. Settings were kept.')
        if any(os.getenv(key) for key in ('CLOUDFLARE_API_TOKEN','CLOUDFLARE_ACCOUNT_ID','SDSS_AI_SETTINGS_FILE')):
            raise SystemExit('External settings take precedence. Clear overrides before configuring a local file.')
        with warnings.catch_warnings():
            warnings.simplefilter('error', GetPassWarning)
            account = getpass('Cloudflare account ID (hidden): ')
            token = getpass('Workers AI API token (hidden): ')
        verify_and_save(account,token)
        print('Verified and saved backend/ai.local.json.')
    except AIConnectionError as exc:
        raise SystemExit(str(exc)) from None
    except (GetPassWarning,KeyboardInterrupt,EOFError,OSError):
        raise SystemExit('Could not complete private input or save the settings. Check the terminal and file permissions.') from None


def main():
    import tkinter as tk
    from tkinter import ttk
    window=tk.Tk();window.title('SSDSS - Connect AI service');window.geometry('660x450')
    panel=ttk.Frame(window,padding=24);panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='Connect Cloudflare Workers AI',font=('Segoe UI',14,'bold')).pack(anchor='w')
    ttk.Label(panel,text='Copy the Account ID and API token from Cloudflare into this window.\nKeep this window private while entering your details.',wraplength=600).pack(anchor='w',pady=14)
    ttk.Label(panel,text='Cloudflare Account ID').pack(anchor='w')
    account=ttk.Entry(panel,width=65);account.pack(fill='x',pady=(4,12))
    ttk.Label(panel,text='Workers AI API token (hidden)').pack(anchor='w')
    token=ttk.Entry(panel,show='*',width=65);token.pack(fill='x',pady=(4,12))
    status=tk.StringVar(value='Connect and save runs one short AI test using your free allowance.')
    ttk.Label(panel,textvariable=status,wraplength=600).pack(anchor='w',pady=12)
    outcomes=queue.Queue()
    def check(values):
        try:verify_and_save(*values);outcomes.put('SUCCESS - AI connection verified and settings saved. You may close this window.')
        except AIConnectionError as error:outcomes.put(str(error))
        except OSError:outcomes.put('Could not save the settings. Existing settings were kept.')
        except Exception:outcomes.put('The connection check could not finish. Please retry. Existing settings were kept.')
    def poll():
        try:message=outcomes.get_nowait()
        except queue.Empty:window.after(100,poll);return
        status.set(message);button.configure(state='normal');account.configure(state='normal');token.configure(state='normal')
        if message.startswith('SUCCESS'):token.delete(0,'end')
    def submit():
        values=(account.get(),token.get());button.configure(state='disabled');account.configure(state='disabled');token.configure(state='disabled')
        status.set('Checking the AI connection...');threading.Thread(target=check,args=(values,),daemon=True).start();window.after(100,poll)
    button=ttk.Button(panel,text='Connect and save',command=submit);button.pack(anchor='w',pady=8)
    ttk.Label(panel,text='Credentials are saved locally in backend/ai.local.json, excluded from GitHub.\nThis check sends only a short test message; it does not change project data.',wraplength=600).pack(anchor='w',pady=12)
    account.focus_set();window.mainloop()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Test effective settings without saving')
    mode.add_argument('--terminal',action='store_true',help='Verify and save with hidden prompts')
    args=parser.parse_args()
    if args.check or args.terminal:
        terminal(args.check)
    else:
        main()
