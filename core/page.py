"""page.html -> page.h, for the runner.  Run it after changing the page; tests/test_run.py notices if it was forgotten."""
import os; here=os.path.dirname(os.path.abspath(__file__)); t=open(here+'/page.html',encoding='utf8').read(); q=lambda l: l.replace('\\','\\\\').replace('"','\\"').replace('?','\\?')
l=t.split('\n'); open(here+'/page.h','w',encoding='utf8',newline='\n').write('/* written by page.py from page.html */\nstatic const char af_page[]=\n'+''.join(f'"{q(x)}'+('\\n' if i<len(l)-1 else '')+'"\n' for i,x in enumerate(l))+';\n')
