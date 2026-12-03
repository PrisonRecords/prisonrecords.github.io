using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
class LegalMap {
 [STAThread] static void Main() {
   string dir=AppDomain.CurrentDomain.BaseDirectory;
   string exe=Path.Combine(dir,@"runtime\pythonw.exe");
   if(!File.Exists(exe)||!File.Exists(Path.Combine(dir,"Working map.json"))) {
     MessageBox.Show("Extract the entire ZIP into a writable folder. Open Legal Map.exe from that folder.","Legal Map");
     return;
   }
   try {
     var start=new ProcessStartInfo(exe,"-B editor.py --governors");
     start.WorkingDirectory=dir;
     start.UseShellExecute=false;
     foreach(var k in new[]{"PYTHONHOME","PYTHONPATH","QT_PLUGIN_PATH","QT_QPA_PLATFORM","QT_QPA_PLATFORM_PLUGIN_PATH"}) start.EnvironmentVariables.Remove(k);
     start.RedirectStandardError=true;
     using(var p=Process.Start(start)){
       string errors=p.StandardError.ReadToEnd();
       p.WaitForExit();
       if(p.ExitCode!=0 && errors.Length>0) MessageBox.Show(errors,"Legal Map");
     }
   }catch(Exception e){MessageBox.Show(e.Message,"Legal Map");}
 }
}
