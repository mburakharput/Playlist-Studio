"""Library operations with durable workspaces, snapshots and mutation journals."""
import csv
import io
import json
import re
import uuid
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from matching import norm, title_key, best_match

CATEGORIES=('Belirsiz','Hareketli','Slow','Arada')

def artists(track): return ', '.join(a.get('name','') for a in track.get('artists',[]) if a)
def valid_uri(uri): return bool(re.fullmatch(r'spotify:track:[A-Za-z0-9]+',uri or ''))
def track_from_entry(entry): return entry.get('item') or entry.get('track') or {}
def unique(tracks):
    seen=set();result=[]
    for t in tracks:
        u=t.get('uri')
        if valid_uri(u) and u not in seen: seen.add(u);result.append(t)
    return result

def compare(groups, mode):
    if not groups: return []
    if len(groups)==1:return unique(groups[0])
    sets=[{t.get('uri') for t in g} for g in groups]
    allowed=set.union(*sets) if mode=='Birleşim' else set.intersection(*sets) if mode=='Ortak' else sets[0]-set.union(*sets[1:])
    return unique(t for g in groups for t in g if t.get('uri') in allowed)

def duplicate_report(tracks):
    counts=Counter(t.get('uri') for t in tracks if valid_uri(t.get('uri')))
    versions={}
    for t in unique(tracks):
        key=(norm(artists(t)),title_key(t.get('name','')))
        versions.setdefault(key,[]).append(t)
    return counts,{k:v for k,v in versions.items() if len(v)>1}

def filter_rule(tracks, rule, label):
    result=[]
    for t in unique(tracks):
        tags=label(t['uri'])
        if rule.get('category') and tags.get('category','Belirsiz')!=rule['category']: continue
        if rule.get('artist') and norm(rule['artist']) not in norm(artists(t)): continue
        if rule.get('tag') and norm(rule['tag']) not in [norm(x.strip()) for x in tags.get('tags','').split(',')]: continue
        if rule.get('max_seconds') and (not t.get('duration_ms') or t['duration_ms']>rule['max_seconds']*1000): continue
        result.append(t)
    return result[:rule.get('limit') or len(result)]

def read_table(path):
    path=Path(path)
    if path.suffix.lower()=='.xlsx':
        ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist())>50_000_000: raise ValueError('Excel dosyası çok büyük.')
            shared=[]
            if 'xl/sharedStrings.xml' in z.namelist():
                shared=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
            rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
            targets={x.attrib['Id']:x.attrib['Target'] for x in rels}
            sheet=ET.fromstring(z.read('xl/workbook.xml')).find('s:sheets/s:sheet',ns)
            target=targets[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
            import posixpath
            target=posixpath.normpath(posixpath.join('xl',target)) if not target.startswith('/') else target.lstrip('/')
            rows=[]
            for r in ET.fromstring(z.read(target)).findall('s:sheetData/s:row',ns):
                values=[]
                for c in r.findall('s:c',ns):
                    letters=re.sub(r'\d','',c.attrib.get('r','A1'));idx=0
                    for char in letters: idx=idx*26+ord(char)-64
                    if idx>1000: raise ValueError('Çok fazla sütun.')
                    while len(values)<idx: values.append('')
                    v=c.find('s:v',ns);value=v.text if v is not None else ''
                    if c.attrib.get('t')=='s': value=shared[int(value)]
                    if c.attrib.get('t')=='inlineStr': value=''.join(c.find('s:is',ns).itertext())
                    values[idx-1]=value or ''
                rows.append(values)
            return rows
    for encoding in ('utf-8-sig','cp1254'):
        try: text=path.read_text(encoding=encoding);break
        except UnicodeDecodeError: continue
    else: raise ValueError('Dosya kodlaması okunamadı.')
    try: dialect=csv.Sniffer().sniff(text[:4096],delimiters=',;\t|')
    except csv.Error: dialect=csv.excel
    return list(csv.reader(io.StringIO(text),dialect))

def table_rows(table, artist_col, title_col, uri_col=None):
    rows=[];bad=[]
    for n,values in enumerate(table[1:],2):
        value=lambda i: str(values[i]).strip() if i is not None and i<len(values) else ''
        a,t,u=value(artist_col),value(title_col),value(uri_col)
        if valid_uri(u): rows.append({'artist':a,'title':t,'uri':u})
        elif a and t: rows.append({'artist':a,'title':t})
        elif any(values): bad.append(n)
    return rows,bad

def parse_text(text):
    rows=[];bad=[]
    for n,line in enumerate(text.splitlines(),1):
        line=line.strip()
        if not line: continue
        match=re.fullmatch(r'(?:https://open\.spotify\.com/track/|spotify:track:)([A-Za-z0-9]+)(?:\?\S*)?',line)
        if match: rows.append({'artist':'','title':'','uri':'spotify:track:'+match[1]});continue
        line=re.sub(r'^\d+[.)]\s*','',line)
        parts=re.split(r'\s+[—–-]\s+|;|\t|\s+\|\s+',line,maxsplit=1)
        if len(parts)==2 and all(x.strip() for x in parts): rows.append({'artist':parts[0].strip(),'title':parts[1].strip()})
        else: bad.append(n)
    return rows,bad

def write_table(path, headers, rows):
    path=Path(path);rows=[headers]+[list(x) for x in rows]
    if path.suffix.lower()!='.xlsx':
        with path.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f,delimiter='\t' if path.suffix.lower()=='.tsv' else ',')
            # Spreadsheet formula injection is disabled in textual exports.
            writer.writerows([("'"+str(v)) if str(v).startswith(('=','+','-','@')) else v for v in row] for row in rows)
        return
    from xml.sax.saxutils import escape
    xml=['<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
    for r,values in enumerate(rows,1):
        xml.append('<row r="%s">'%r)
        for c,value in enumerate(values,1):
            column='';i=c
            while i: i,rem=divmod(i-1,26);column=chr(65+rem)+column
            xml.append('<c r="%s%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'%(column,r,escape(str(value or ''))))
        xml.append('</row>')
    xml.append('</sheetData></worksheet>')
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml','<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Playlist" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr('xl/worksheets/sheet1.xml',''.join(xml))


class Library:
    def __init__(self, spotify, store): self.api=spotify;self.store=store

    def label(self, uri): return self.store.get('label',uri,{'category':'Belirsiz','tags':'','note':''})

    def expected(self, pid): return self.store.get('playlist-meta',pid,{}).get('category','Belirsiz')

    def conflicts(self, pid, tracks):
        expected=self.expected(pid)
        return [t for t in unique(tracks) if expected!='Belirsiz' and self.label(t['uri'])['category'] not in ('Belirsiz','Arada',expected)]

    def snapshot(self, pid):
        meta=self.api.playlist(pid);entries=self.api.entries(pid)
        # A second metadata read detects changes while pages were downloaded.
        if self.api.playlist(pid).get('snapshot_id')!=meta.get('snapshot_id'): raise RuntimeError('Playlist okunurken değişti. Tekrar deneyin.')
        key=uuid.uuid4().hex
        value={'id':key,'playlist':meta,'entries':entries}
        self.store.put('backup',key,value)
        return value

    def journal(self, action, **fields):
        item={'id':uuid.uuid4().hex,'action':action,'status':'Çalışıyor','added':[],'removed':[],**fields}
        self.store.put('operation',item['id'],item);return item

    def add(self, pid, tracks):
        tracks=unique(tracks)
        if self.conflicts(pid,tracks): raise ValueError('Hedef listenin Hareketli/Slow tercihiyle çelişen parçalar var. Önce etiketleri kontrol edin.')
        backup=self.snapshot(pid)
        existing={track_from_entry(e).get('uri') for e in backup['entries']}
        pending=[t['uri'] for t in tracks if t['uri'] not in existing]
        job=self.journal('Ekle',target=pid,backup=backup['id'],skipped=len(tracks)-len(pending))
        try:
            expected_snapshot=backup['playlist'].get('snapshot_id')
            for i in range(0,len(pending),100):
                # A previous batch may have succeeded before another Spotify
                # client changed the playlist. Never continue from a stale state.
                if i:
                    live_snapshot=self.api.playlist(pid).get('snapshot_id') if expected_snapshot else None
                    if not live_snapshot or live_snapshot!=expected_snapshot:
                        raise RuntimeError('Playlist toplu ekleme sırasında değişti. Tamamlanan parçalar kaydedildi; canlı listeyi kontrol edin.')
                batch=pending[i:i+100]
                result=self.api.request('/playlists/'+pid+'/items','POST',{'uris':batch})
                job['added'].extend(batch)
                expected_snapshot=result.get('snapshot_id')
                job['snapshot_after']=expected_snapshot
                self.store.put('operation',job['id'],job)
            job['status']='Tamamlandı';return job
        except Exception:
            job['status']='Durdu; canlı listeyi kontrol edin';raise
        finally: self.store.put('operation',job['id'],job)

    def transfer(self, source, target, tracks, move=False):
        if source==target: raise ValueError('Kaynak ve hedef aynı olamaz.')
        tracks=unique(tracks)
        if not tracks:
            raise ValueError('Kopyalanacak veya taşınacak geçerli Spotify parçası bulunamadı.')
        # Preserve the source before the first mutation; never remove on copy failure.
        backup=self.snapshot(source) if move else None
        selected=[t['uri'] for t in tracks]
        if move:
            source_uris={track_from_entry(entry).get('uri') for entry in backup['entries']}
            if any(uri not in source_uris for uri in selected):
                raise ValueError('Seçilen parçalar kaynak playlist ile eşleşmiyor. Listeyi yeniden açın.')
        result=self.add(target,tracks)
        if not move:return result
        job=self.journal('Taşı',source=source,target=target,backup=backup['id'],copy_operation=result['id'])
        try:
            # Target copy is complete, but another client may have edited the
            # source meanwhile. Never delete from a changed source playlist.
            if self.api.entries(source) != backup['entries']:
                raise ValueError('Kaynak playlist kopyalama sırasında değişti. Hedef kopya korundu; kaynak silinmedi.')
            for i in range(0,len(selected),100):
                batch=selected[i:i+100]
                self.api.request('/playlists/'+source+'/items','DELETE',{'items':[{'uri':u} for u in batch]})
                job['removed'].extend(batch);self.store.put('operation',job['id'],job)
            job['status']='Tamamlandı';return job
        except Exception:
            job['status']='Taşıma durdu; hedef kopyası korundu';raise
        finally:self.store.put('operation',job['id'],job)

    def restore(self, backup_id, name):
        backup=self.store.get('backup',backup_id)
        if not backup: raise ValueError('Yedek bulunamadı.')
        entries=[track_from_entry(e) for e in backup['entries']]
        uris=[t.get('uri') for t in entries if valid_uri(t.get('uri'))]
        target=self.api.create(name)
        job=self.journal('Yedekten yeni liste',target=target['id'],backup=backup_id,skipped=len(entries)-len(uris))
        try:
            expected_snapshot=None
            for i in range(0,len(uris),100):
                # Restore may span multiple requests. Stop rather than write
                # into a playlist another Spotify client has since modified.
                if i:
                    live_snapshot=self.api.playlist(target['id']).get('snapshot_id') if expected_snapshot else None
                    if not live_snapshot or live_snapshot!=expected_snapshot:
                        raise RuntimeError('Geri yüklenen playlist işlem sırasında değişti. Tamamlanan parçalar korundu; listeyi kontrol edin.')
                batch=uris[i:i+100]
                result=self.api.request('/playlists/'+target['id']+'/items','POST',{'uris':batch})
                job['added'].extend(batch)
                expected_snapshot=result.get('snapshot_id')
                job['snapshot_after']=expected_snapshot
                self.store.put('operation',job['id'],job)
            job['status']='Tamamlandı';return target
        except Exception:job['status']='Kısmi geri yükleme';raise
        finally:self.store.put('operation',job['id'],job)

    def clean_duplicates(self, pid):
        backup=self.snapshot(pid)
        tracks=[track_from_entry(e) for e in backup['entries']]
        if any(not valid_uri(t.get('uri')) for t in tracks):
            raise ValueError('Liste yerel, erişilemeyen veya şarkı dışı kayıt içeriyor. Orijinali korumak için tekrarsız yeni liste oluşturun.')
        cleaned=unique(tracks)
        if len(cleaned)==len(tracks):return {'removed_count':0}
        # Spotify's replace request is limited to 100 URIs. Replacing the
        # first batch then appending the rest would temporarily truncate the
        # original playlist and might leave it incomplete on failure.
        if len(cleaned)>100:
            raise ValueError('100’den fazla benzersiz parça var. Orijinal playlist korunuyor; tekrarsız yeni liste oluşturun.')
        if self.api.playlist(pid).get('snapshot_id')!=backup['playlist'].get('snapshot_id'):
            raise RuntimeError('Önizlemeden sonra liste değişti; temizlik uygulanmadı.')
        job=self.journal('Aynı URI tekrarlarını temizle',target=pid,backup=backup['id'],removed_count=len(tracks)-len(cleaned),written=0)
        try:
            result=self.api.request('/playlists/'+pid+'/items','PUT',
                                    {'uris':[t['uri'] for t in cleaned]})
            job['written']=len(cleaned)
            job['snapshot_after']=result.get('snapshot_id')
            job['status']='Tamamlandı';return job
        except Exception:
            job['status']='Temizlik sonucu belirsiz; yedekten yeni liste oluşturun';raise
        finally:self.store.put('operation',job['id'],job)

    def undo_add(self, operation_id):
        original=self.store.get('operation',operation_id)
        if not original or original['action']!='Ekle' or original.get('undone'): raise ValueError('Bu işlem geri alınamaz; yedekten yeni liste oluşturabilirsiniz.')
        pending=[u for u in original['added'] if u not in original.get('undo_removed',[])]
        current=self.snapshot(original['target'])
        expected=original.get('undo_snapshot',original.get('snapshot_after'))
        if expected and current['playlist'].get('snapshot_id')!=expected:
            raise ValueError('Playlist ekleme işleminden sonra değişmiş. Başka değişiklikleri silmemek için geri alma durduruldu.')
        snapshot_id=current['playlist'].get('snapshot_id')
        try:
            for i in range(0,len(pending),100):
                batch=pending[i:i+100]
                result=self.api.request('/playlists/'+original['target']+'/items','DELETE',{'items':[{'uri':u} for u in batch],'snapshot_id':snapshot_id})
                original.setdefault('undo_removed',[]).extend(batch)
                snapshot_id=result.get('snapshot_id')
                original['undo_snapshot']=snapshot_id
                self.store.put('operation',operation_id,original)
            original['undone']=True;original['status']='Geri alındı'
        finally:self.store.put('operation',operation_id,original)

    def remove_positions(self, pid, positions, expected_at_positions=None):
        positions=sorted(set(positions))
        if not positions:raise ValueError('Çıkarılacak parça seçin.')
        if len(positions)>100:raise ValueError('Bir seferde en fazla 100 parça çıkarılabilir.')
        backup=self.snapshot(pid);entries=backup['entries']
        if any(not isinstance(position,int) or position<0 or position>=len(entries) for position in positions):
            raise ValueError('Seçilen parçaların konumu playlist ile eşleşmiyor. Listeyi yeniden açın.')
        selected=[track_from_entry(entries[position]) for position in positions]
        if expected_at_positions is not None and (set(expected_at_positions)!=set(positions) or
                any(selected[index].get('uri')!=expected_at_positions[position]
                    for index,position in enumerate(positions))):
            raise ValueError('Playlist önizlemeden sonra değişti. Yanlış parça çıkarılmaması için listeyi yeniden açın.')
        if any(not valid_uri(track.get('uri')) for track in selected):
            raise ValueError('Yerel veya erişilemeyen kayıt seçimi çıkarılamıyor.')
        grouped={}
        for position,track in zip(positions,selected):grouped.setdefault(track['uri'],[]).append(position)
        job=self.journal('Çıkar',target=pid,backup=backup['id'],positions=positions,removed=[track['uri'] for track in selected],undo_positions=[])
        try:
            result=self.api.request('/playlists/'+pid+'/items','DELETE',{'items':[{'uri':uri,'positions':indexes} for uri,indexes in grouped.items()],'snapshot_id':backup['playlist'].get('snapshot_id')})
            job['snapshot_after']=result.get('snapshot_id');job['status']='Tamamlandı';return job
        except Exception:
            job['status']='Çıkarma sonucu belirsiz; canlı listeyi kontrol edin';raise
        finally:self.store.put('operation',job['id'],job)

    def move_range(self, pid, start, length, insert_before, expected_uris=None):
        backup=self.snapshot(pid);entries=backup['entries'];count=len(entries)
        if expected_uris is not None and [track_from_entry(entry).get('uri') for entry in entries]!=list(expected_uris):
            raise ValueError('Playlist önizlemeden sonra değişti. Yanlış sıralama yapılmaması için listeyi yeniden açın.')
        if any(not valid_uri(track_from_entry(entry).get('uri')) for entry in entries):
            raise ValueError('Yerel, erişilemeyen veya şarkı dışı kayıt içeren listede sıra değiştirilemiyor.')
        if length<1 or start<0 or start+length>count or insert_before<0 or insert_before>count:
            raise ValueError('Seçilen parça konumu artık geçerli değil. Listeyi yeniden açın.')
        if start<=insert_before<=start+length:raise ValueError('Parça zaten bu sırada.')
        job=self.journal('Sıralama',target=pid,backup=backup['id'],range_start=start,range_length=length,insert_before=insert_before)
        try:
            result=self.api.request('/playlists/'+pid+'/items','PUT',{'range_start':start,'range_length':length,'insert_before':insert_before,'snapshot_id':backup['playlist'].get('snapshot_id')})
            job['snapshot_after']=result.get('snapshot_id');job['status']='Tamamlandı';return job
        except Exception:
            job['status']='Sıralama sonucu belirsiz; canlı listeyi kontrol edin';raise
        finally:self.store.put('operation',job['id'],job)

    def undo_edit(self, operation_id):
        original=self.store.get('operation',operation_id)
        if not original or original.get('undone'):raise ValueError('Bu işlem geri alınamıyor.')
        if original['action']=='Ekle':return self.undo_add(operation_id)
        if original['action'] not in ('Çıkar','Sıralama') or original.get('status')!='Tamamlandı':
            raise ValueError('Bu işlem güvenli biçimde otomatik geri alınamıyor.')
        backup=self.store.get('backup',original['backup'])
        if not backup:raise ValueError('İşlem öncesi yedek bulunamadı.')
        current=self.api.playlist(original['target']).get('snapshot_id')
        expected=original.get('undo_snapshot',original.get('snapshot_after'))
        if not expected or current!=expected:raise ValueError('Playlist bu işlemden sonra değişmiş. Başka değişiklikleri ezmemek için otomatik geri alma durduruldu.')
        if original['action']=='Çıkar':
            entries=backup['entries']
            try:
                for position in original['positions']:
                    if position in original.get('undo_positions',[]):continue
                    uri=track_from_entry(entries[position]).get('uri')
                    result=self.api.request('/playlists/'+original['target']+'/items','POST',{'uris':[uri],'position':position})
                    original.setdefault('undo_positions',[]).append(position)
                    original['undo_snapshot']=result.get('snapshot_id');self.store.put('operation',operation_id,original)
            except Exception:
                original['status']='Geri alma kısmi; canlı listeyi kontrol edin';raise
        else:
            start=original['range_start'];length=original['range_length'];target=original['insert_before']
            moved_start=target if target<start else target-length
            restore_before=start+length if target<start else start
            try:
                result=self.api.request('/playlists/'+original['target']+'/items','PUT',{'range_start':moved_start,'range_length':length,'insert_before':restore_before,'snapshot_id':current})
                original['undo_snapshot']=result.get('snapshot_id')
            except Exception:
                original['status']='Geri alma sonucu belirsiz; canlı listeyi kontrol edin';raise
        original['undone']=True;original['status']='Geri alındı';self.store.put('operation',operation_id,original)

    def scan(self, workspace, progress=lambda *a:None):
        pid=workspace['playlist_id']
        existing={t.get('uri') for t in self.api.tracks(pid)}
        rows=workspace.setdefault('results',[])
        # A resumed workspace must not offer tracks added since the last run.
        for row in rows:
            uri=row['track'].get('uri')
            if uri in existing:row.update(status='Zaten var',selected=False)
            elif row['status']=='Zaten var':row.update(status='Kontrol et',selected=False,reason='Önceki mevcut kayıt artık listede değil; kontrol edin')
        self.store.put('workspace',workspace['id'],workspace)
        for index in range(len(rows),len(workspace['inputs'])):
            self.api.control.check()
            source=workspace['inputs'][index]
            key=norm(source.get('artist',''))+'|'+title_key(source.get('title',''))
            saved=self.store.get('match',key)
            uri=source.get('uri') or (saved or {}).get('uri')
            if uri:
                t=self.api.request('/tracks/'+uri.split(':')[-1]);score=100;strong=True;reason='Spotify bağlantısı' if source.get('uri') else 'Hatırlanan seçiminiz'
            else:
                found=best_match(source['artist'],source['title'],self.api.search(source['artist'],source['title']))
                t,score,strong=found if found else ({},0,False)
                score=round(score*100);reason='Sanatçı ve başlık aynı' if strong else 'Başlık veya sanatçı farklı; sürümü kontrol edin' if t else 'Aramalarda uygun kayıt bulunamadı'
            status='Zaten var' if t.get('uri') in existing else 'Güçlü eşleşme' if strong else 'Kontrol et' if t else 'Bulunamadı'
            rows.append({'source':source,'track':t,'score':score,'status':status,'reason':reason,'selected':status=='Güçlü eşleşme'})
            self.store.put('workspace',workspace['id'],workspace)
            progress(index+1,len(workspace['inputs']))
        return workspace

    def remember(self, source, track):
        key=norm(source.get('artist',''))+'|'+title_key(source.get('title',''))
        self.store.put('match',key,{'uri':track['uri']})
