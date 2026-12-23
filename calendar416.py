from pathlib import Path as P
import re,zipfile
s=P('calendar413.py').read_text('utf-8-sig').split('def fix')[0].replace('calendar413','calendar416').replace('calendar412','calendar415').replace('4.13','4.16').replace('4.12','4.15')
for a,b,c in [('05771D4E-0662-4711-98DD-52E46FFBE720','82501A12-C784-4B7E-BEBC-BBD89643D156','55DBEA2A-8EFF-4435-86E0-28A83BDB82D9'),('D31BA677-82BC-4321-92B8-2DA7BB09C471','198E7762-7396-4F71-9468-57CA2126C63D','6BEB7310-A1C2-4947-9B51-66273389F39E')]:
 s=s.replace(b,c).replace(a,b)
exec(s)
put('Sync.cs',read('Sync.cs').replace('public string Local,Remote,Calendar,Hash,ETag,Title;', '''public string Local,Remote,Calendar,Hash,ETag,Title,Pending;
 public Link Copy(){return (Link)MemberwiseClone();}'''))
put('Connect.cs',read('Connect.cs').replace('if(!settings.Enabled)return;\n  var off=', 'if(!settings.Enabled&&!settings.Instant)return;\n  var off=').replace('off.Account="";off.TwoWay=false;', 'off.Account="";off.Quick="-";off.TwoWay=false;'))
put('Pro.cs',read('Pro.cs').replace('삭제 및 충돌은 보류됩니다.','즉시 반영을 켠 뒤 직접 삭제한 연결 일정만 Google에서도 삭제하며 충돌은 보류합니다.'))
p=v/'Calendar.cs'
t=p.read_text('utf-8-sig').replace('var updated=new Book{Links=book.Links,','var updated=new Book{Links=book.Links.Select(l=>l.Copy()).ToList(),').replace('updated.Save(Book.FileName);book=updated;AfterEdit();','''if(old!=null)QueueLinked(updated,old,result==DialogResult.Abort);
 updated.Save(Book.FileName);book=updated;AfterEdit();''').replace('incoming.Save(Book.FileName);','foreach(var link in incoming.Links)link.Pending=null;incoming.Save(Book.FileName);')
put('Calendar.cs',t)
put('Editor.cs',read('Editor.cs').replace(' public Editor(Entry original',' public bool CloudDelete;\n public Editor(Entry original').replace('this,Item.Repeat>0?"이 반복 일정 전체를 삭제할까요?":"이 일정을 삭제할까요?",','this,(Item.Repeat>0?"이 반복 일정 전체를 삭제할까요?":"이 일정을 삭제할까요?")+(CloudDelete?"\\n연결된 Google 캘린더에서도 삭제됩니다.":""),'))
put('Calendar.cs',p.read_text('utf-8-sig').replace('if(moveTo.HasValue)editor.MoveStart','editor.CloudDelete=old!=null&&settings.Instant&&LinkedForQuick(old)!=null;\n if(moveTo.HasValue)editor.MoveStart'))
t=read('AutoSync.cs').replace('public string Account="";','''public string Account="",Quick="";
  public bool Instant{get{return !String.IsNullOrEmpty(Quick)&&Quick!="-";}}''').replace('KeepDate,Notify,Account);','KeepDate,Notify,Account,Quick);').replace('s.Length==9&&','(s.Length==9||s.Length==10)&&').replace('Account=s[8]','Account=s[8],Quick=s.Length==10?s[9]:""')
t=t.replace('bool autoBusy;',r'''bool autoBusy;
 DateTime quickNext=DateTime.MaxValue;
 Link LinkedForQuick(Entry old){
  try{
   var g=Google.Load();
   if(g==null||AccountKey(g)==""||settings.Instant&&settings.Quick!=AccountKey(g))return null;
   var link=book.Links.SingleOrDefault(l=>l.Local==old.Id&&l.Calendar==g.CalendarId);
   if(link==null||String.IsNullOrEmpty(link.Remote)||String.IsNullOrEmpty(link.ETag))return null;
   return link;
  }catch{return null;}
 }
 void QueueLinked(Book updated,Entry old,bool deleting){
  if(settings.Quick=="-")return;
  var prior=LinkedForQuick(old);if(prior==null)return;
  var link=updated.Links.Single(l=>l.Local==prior.Local&&l.Calendar==prior.Calendar);
  var item=updated.Items.SingleOrDefault(x=>x.Id==old.Id);
  if(!deleting&&(item==null||Bridge.Hash(item)==prior.Hash)){link.Pending=null;return;}
  var g=Google.Load();string key=AccountKey(g);
  if(key==""||g.CalendarId!=prior.Calendar)return;
  if(!settings.Instant){
   var next=Preferences.Read(settings.Encode());
   string question=deleting?"이번 삭제를 Google 캘린더에도 반영할까요?":"이번 수정을 Google 캘린더에도 반영할까요?";
   next.Quick=MessageBox.Show(this,question+"\n\n예를 선택하면 앞으로도 이미 연결된 일정의 수정과 삭제를 바로 전송합니다. PC 전용 일정은 이 기능으로 전송하지 않습니다. 환경설정에서 변경할 수 있습니다.","Google 즉시 반영",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes?key:"-";
   SavePreferences(next,monday,quiet,zoomOnClick);settings=next;
  }
  if(settings.Quick==key)link.Pending=key+(deleting?":D":":U:"+Bridge.Hash(item));
 }
 static bool PendingFor(Link l,string key){
  return l!=null&&!String.IsNullOrEmpty(key)&&key!="-"&&l.Pending!=null&&l.Pending.StartsWith(key+":",StringComparison.Ordinal);
 }
 static bool QuickAllowed(Change c,string key){
  if(!PendingFor(c.Prior,key)||c.Blocked||c.Conflict||c.PreviousCalendar)return false;
  if(c.Prior.Pending==key+":D")return c.Pc==null&&(c.Kind=="연결 정리"||c.Kind=="Google에서 삭제"&&c.Tag==c.Prior.ETag&&!String.IsNullOrEmpty(c.Tag));
  return c.Pc!=null&&c.Prior.Pending==key+":U:"+Bridge.Hash(c.Pc)&&(c.Kind=="연결 갱신"||c.Kind=="Google 수정"&&c.Tag==c.Prior.ETag&&!String.IsNullOrEmpty(c.Tag));
 }
 void ScheduleQuick(){
  quickNext=DateTime.MaxValue;
  if(!settings.Instant)return;
  if(book.Links.Any(l=>PendingFor(l,settings.Quick))){
   quickNext=DateTime.UtcNow;SetAutoStatus("PC에 저장했습니다. 연결된 일정 변경을 Google에 반영합니다.","Google 전송 대기");
  }else if(!settings.Enabled)SetAutoStatus("연결 일정 수정·삭제 즉시 반영 사용 중","Google 즉시 반영");
 }''')
t=t.replace('Interval=5000','Interval=1000').replace('Links=source.Links.ToList()', 'Links=source.Links.Select(l=>l.Copy()).ToList()').replace(' }\n void AfterEdit(){','  ScheduleQuick();\n }\n void AfterEdit(){\n  ScheduleQuick();').replace('autoNext=DateTime.UtcNow.AddSeconds(10);','autoNext=DateTime.UtcNow;')
t=t.replace('if(autoBusy||!settings.Enabled||DateTime.UtcNow<autoNext||!FreeForSync())return;', '''bool quick=settings.Instant&&DateTime.UtcNow>=quickNext;
  if(autoBusy||(!quick&&(!settings.Enabled||DateTime.UtcNow<autoNext))||!FreeForSync())return;''').replace('autoNext=DateTime.UtcNow.AddMinutes(options.Minutes);','if(quick)quickNext=DateTime.UtcNow.AddSeconds(30);else autoNext=DateTime.UtcNow.AddMinutes(options.Minutes);').replace('if(AccountKey(g)!=options.Account)','if(AccountKey(g)!=(quick?options.Quick:options.Account))')
t=t.replace('var jobs=plan.Where(c=>Allowed(c,options.TwoWay)).ToList();','''if(quick)plan=plan.Where(c=>PendingFor(c.Prior,options.Quick)).ToList();
   var jobs=plan.Where(c=>quick?QuickAllowed(c,options.Quick):Allowed(c,options.TwoWay)&&!PendingFor(c.Prior,options.Quick)).ToList();''')
t=t.replace('if(!FreeForSync()){autoNext=DateTime.UtcNow.AddSeconds(15);return;}','if(!FreeForSync()){if(quick)quickNext=DateTime.UtcNow;else autoNext=DateTime.UtcNow.AddSeconds(15);return;}').replace('if(current())autoNext=DateTime.UtcNow.AddSeconds(15);','if(current()){if(quick)quickNext=DateTime.UtcNow;else autoNext=DateTime.UtcNow.AddSeconds(15);}')
t=t.replace('g.Last=DateTime.Now','if(quick)quickNext=DateTime.MaxValue;\n   g.Last=DateTime.Now').replace('SetAutoStatus("연결 또는 저장 오류 · 다음 주기에 재시도합니다. 수동 비교에서 확인하세요."','SetAutoStatus(quick?"PC 변경을 보관했습니다. 30초 후 다시 시도합니다.":"연결 또는 저장 오류 · 다음 주기에 재시도합니다. 수동 비교에서 확인하세요."')
t=t.replace('PC 일정 저장 후 10초 뒤 동기화','PC 일정 저장 직후 양방향 동기화').replace('var note=L(panel,"",18,268,352,90,14,Muted);','''var instant=check("연결 일정 수정·삭제 → Google 즉시 반영",262,linked&&settings.Quick==key);instant.Enabled=linked;
  var note=L(panel,"",18,296,355,70,13,Muted);''').replace('var status=L(panel,"",18,362,350,68,13,Teal,true);','var status=L(panel,"",18,368,350,64,13,Teal,true);')
a=t.index('   note.Text=');b=t.index('\n',a)
t=t[:a]+r'''   note.Text=(on.Checked?(direction.SelectedIndex==1?"양방향은 기존 PC 일정과 메모 전체를 전송합니다.":"정기적으로 Google → PC 가져오기."):"정기 동기화 꺼짐.")+"\n"+(instant.Checked?"수정·삭제는 별도로 즉시 전송합니다. 충돌은 보류합니다.":"Google 삭제는 수동 검토합니다.");'''+t[b:]
t=t.replace('on.CheckedChanged+=','instant.CheckedChanged+=(s,e)=>refresh();on.CheckedChanged+=').replace('Account=on.Checked?key:"",','Quick=instant.Checked?key:linked?"-":settings.Quick,Account=on.Checked?key:"",')
put('AutoSync.cs',t)
put('Guide.txt','Walter Calendar PRO 4.16\n환경설정 → 연결 일정 수정·삭제 → Google 즉시 반영. 정기 동기화와 별개로 이미 연결된 일정의 변경을 전송합니다. 전송 오류 시 30초 후 재시도하고 충돌은 보류합니다. 기존 미연결 일정을 보내려면 양방향 설정을 이용하세요.\n'+read('Guide.txt'))
put('qa.cmd',read('qa.cmd'))
put('publish416.py',read('publish415.py').replace('4.15','4.16').replace('4.14','4.15').replace('verify415','verify416').replace("assert old.exists() and (p/exe).read_bytes()==Path('first415.exe').read_bytes()","assert old.read_bytes()==(p/exe).read_bytes()"))
