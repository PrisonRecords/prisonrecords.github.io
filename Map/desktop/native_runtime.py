"""Collect the portable CPython and Qt dependencies from a clean Windows venv."""
from pathlib import Path
import os, shutil, sys, zipfile

def assemble(dest):
    base=Path(sys.base_prefix)
    site=Path(sys.prefix)/'Lib/site-packages'
    def cp(src,relative):
        t=dest/relative
        t.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,t)
    for name in ('python.exe','pythonw.exe','python3.dll','python314.dll','LICENSE.txt','vcruntime140.dll','vcruntime140_1.dll'):
        cp(base/name,name)
    for f in (base/'DLLs').iterdir():
        if f.suffix in ('.dll','.pyd') and not f.name.startswith(('tcl','tk','_tkinter','_test','_ctypes_test','libtommath','sqlite','_sqlite','_remote_debugging')):
            cp(f,f.name)
    lib=base/'Lib'
    with zipfile.ZipFile(dest/'python314.zip','w',zipfile.ZIP_DEFLATED) as z:
        for d,dirs,files in os.walk(lib):
            dirs[:]=[n for n in dirs if n not in ('__pycache__','site-packages','test','tests','idlelib','turtledemo','ensurepip','tkinter','venv','sqlite3')]
            for name in files:
                f=Path(d,name)
                if f.suffix=='.py':z.write(f,f.relative_to(lib).as_posix())
    (dest/'python314._pth').write_text('python314.zip\n.\n..\n')
    for package in ('shiboken6','PySide6'):
        for f in (site/package).glob('*.py'):cp(f,f.relative_to(site))
    for f in (site/'PySide6/support').glob('*.py'):cp(f,f.relative_to(site))
    for n in ('Shiboken.pyd','shiboken6.abi3.dll'):cp(site/'shiboken6'/n,'shiboken6/'+n)
    for n in ('pyside6.abi3.dll','QtCore.pyd','QtGui.pyd','QtWidgets.pyd','Qt6Core.dll','Qt6Gui.dll','Qt6Widgets.dll','plugins/platforms/qwindows.dll','plugins/platforms/qoffscreen.dll','plugins/styles/qmodernwindowsstyle.dll'):
        cp(site/'PySide6'/n,'PySide6/'+n)
    for f in (site/'PySide6').glob('msvcp140*.dll'):cp(f,f.name)
    cp(site/'PySide6/concrt140.dll','concrt140.dll')
    for pat in ('shiboken6-*.dist-info','pyside6_essentials-*.dist-info'):
        d=next(site.glob(pat))
        for f in [d/'METADATA',d/'WHEEL',*(d/'licenses').glob('*.txt')]:cp(f,f.relative_to(site))
    (dest/'qt.conf').write_text('[Paths]\nPrefix=PySide6\nPlugins=plugins\n')
    (dest/'NOTICE.txt').write_text("""Runtime for Windows x64. CPython 3.14.10 license is LICENSE.txt.
    This application uses Qt, Qt for Python and Shiboken under the GNU Lesser
    General Public License version 3. The libraries are unmodified, dynamically
    loaded and independently replaceable. Source projects and version tags
    https://code.qt.io/cgit/qt/qtbase.git/tree/?h=v6.12.1
    https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.12.1
    https://github.com/python/cpython/tree/v3.14.10
    The distribution metadata preserves the original publishers' notices.
    """)
