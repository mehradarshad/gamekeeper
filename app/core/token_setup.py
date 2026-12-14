"""Interactive local token setup. Refuse input when echo cannot be disabled."""

if __name__ == "__main__":
    from pathlib import Path
    import getpass, os, re, tempfile
    import warnings
    warnings.simplefilter('error', getpass.GetPassWarning)
    token=getpass.getpass('New GameKeeper token from BotFather (hidden): ').strip()
    if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]{30,}',token):
        raise SystemExit('Invalid token format. Existing settings unchanged.')
    file=Path('.env')
    lines=file.read_text().splitlines() if file.exists() else Path('.env.example').read_text().splitlines()
    lines=[s for s in lines if s.partition('=')[0].strip() not in ('BOT_TOKEN','TELEGRAM_BOT_TOKEN')]
    with tempfile.NamedTemporaryFile(mode='w',dir='.',prefix='.env.',delete=False) as t:
        t.write('BOT_TOKEN='+token+'\n'+'\n'.join(lines)+'\n')
    os.replace(t.name,file)
    print('Saved. Restart GameKeeper.')
