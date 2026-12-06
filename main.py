from common import *
import subprocess

def analyze(target):
    if target:
        data=read_json(target)
        if not isinstance(data,dict): raise ValueError('Expected profile JSON object.')
        checks={k:(data.get(k) if isinstance(data.get(k),bool) else None) for k in ('domain','private','public')}; src='Supplied profile data'
    elif os.name=='nt':
        proc=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command','Get-NetFirewallProfile | Select-Object Name,Enabled | ConvertTo-Json -Compress'],capture_output=True,text=True,timeout=20,check=False)
        if proc.returncode!=0: raise ValueError('Windows firewall query failed; check permissions.')
        try: data=json.loads(proc.stdout)
        except ValueError: raise ValueError('Unexpected firewall output.')
        if isinstance(data,dict): data=[data]
        checks={str(x.get('Name','')).lower():bool(x.get('Enabled')) for x in data if isinstance(x,dict)}; src='Local Windows firewall query'
    else: raise ValueError('Live firewall inspection requires Windows; supply example JSON to test.')
    return result({'Profiles reported':len(checks),'Enabled':sum(v is True for v in checks.values()),'Disabled':sum(v is False for v in checks.values())},{'Profile status':checks,'Source':src},['Profile status only; individual rules and effective network exposure are not audited. No firewall changes.'])

if __name__ == "__main__":
    raise SystemExit(cli('FirewallAudit', 'Press Enter for Windows or Supply Profile JSON', analyze, optional=True, secret=False))
