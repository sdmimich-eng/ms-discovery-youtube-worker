import json, os, re, sys, math, wave, tempfile, subprocess
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageEnhance, ImageFilter
import render_and_upload_v2 as worker

def card(image, text, output, index, total, domain):
    with Image.open(image) as source:
        bg=ImageOps.fit(source.convert('RGB'), (1920,1080), method=Image.Resampling.LANCZOS)
    bg=ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(2))).enhance(.75)
    d=ImageDraw.Draw(bg,'RGBA')
    d.rounded_rectangle((105,150,1815,930),radius=40,fill=(8,18,35,224))
    d.rectangle((105,190,120,890),fill=(56,199,240,255))
    for size in range(64,23,-2):
        f=worker.font(size,False); lines=worker.wrap(d,text,f,1490); lh=math.ceil(size*1.38)
        if len(lines)*lh<=600 and all(d.textlength(line,font=f)<=1490 for line in lines): break
    else: raise RuntimeError('Text passt nicht vollständig auf die Karte')
    y=200+(610-len(lines)*lh)//2
    for line in lines:
        d.text((210,y),line,font=f,fill='white');y+=lh
    d.text((210,860),domain,font=worker.font(28,True),fill=(160,220,255))
    d.text((1710,860),f'{index}/{total}',font=worker.font(28),anchor='ra',fill='white')
    bg.save(output,quality=94)

# The video is an extractive guide, not a new factual source. Keep complete
# sentences and avoid turning an old forecast into confirmed requirements.
UNCERTAIN = re.compile(r'gerüchte|leaks?\b|insiderbericht|spekulati|voraussichtlich|nicht (?:final|offiziell bestätigt)|keine bestätigten', re.I)
PRACTICAL = re.compile(r'prüf|kontrollier|öffne|wähl|schritt|einstellung|beispiel|erkennst|achte|vermeide|wenn |falls |statt |ursache|lösung|sicher|vergleich|test', re.I)
BOILERPLATE = re.compile(r'^(?:werbung|anzeige|lesedauer|inhaltsverzeichnis|deine bewertung|ähnliche beiträge|weiterlesen|cookie|newsletter|jetzt kaufen|affiliate)\b|^in diesem (?:artikel|beitrag|ratgeber)\b', re.I)


def speculative(title, text):
    return bool(re.search(r'windows\s*12\b|gerücht|vorschau|prognose|kommend|release|systemanforderungen|erscheinungstermin|nachfolger', title, re.I) and UNCERTAIN.search(text))


def units_for(title, text):
    title=worker.clean_text(title).rstrip('.!?')
    forecast=speculative(title,text)
    cleaned=worker.clean_text(text)
    protected=re.sub(r'\b(?:z\.\s*B\.|d\.\s*h\.|u\.\s*a\.|bzw\.|ca\.|ggf\.|usw\.|Nr\.)',lambda m:m.group().replace('.','\uE000'),cleaned,flags=re.I)
    candidates=[]; seen=[]
    for i,raw in enumerate(re.split(r'(?<=[.!?])\s+',protected)):
        s=worker.clean_text(raw.replace('\uE000','.'))
        words=s.split()
        if not 6<=len(words)<=45 or len(s)>340 or not s.endswith(('.','!','?')) or BOILERPLATE.search(s):continue
        key=set(re.findall(r'\w+',s.casefold()))
        if not key or any(len(key & old)/len(key | old)>.78 for old in seen):continue
        if forecast and (not UNCERTAIN.search(s) or re.search(r'\d|kauf|aufrüst|nachrüst|pflicht|zwingend|garant',s,re.I)):continue
        seen.append(key)
        candidates.append((i,s,2*bool(PRACTICAL.search(s))+bool(re.search(r'\b(?:nicht|nur|wichtig|unterschied|risiko)\b',s,re.I))))
    if not candidates and not forecast:raise RuntimeError('Kein nutzbarer vollständiger Artikeltext verfügbar')
    first=candidates[:2]; rest=sorted(candidates[2:],key=lambda x:(-x[2],x[0]))
    chosen=list(first); count=sum(len(x[1].split()) for x in chosen)
    for x in rest:
        if len(chosen)>=9:break
        if count+len(x[1].split())<=205:
            chosen.append(x);count+=len(x[1].split())
    result=[title+'.']
    if forecast:
        result.append('Der zugrunde liegende Artikel beschreibt mögliche Entwicklungen. Das ist keine bestätigte Herstellerfreigabe. Prüfe vor einem Kauf den aktuellen Stand beim Hersteller.')
    result.extend(x[1] for x in sorted(chosen))
    if forecast and not chosen:
        result.append('Verbindliche Anforderungen und konkrete Kaufempfehlungen lassen sich aus dieser Quelle nicht ableiten.')
    result.append('Den vollständigen Ratgeber findest du über den Link in der Videobeschreibung.')
    return result


def make_quality_thumbnail(image,title,domain,output,forecast=False):
    with Image.open(image) as source:
        bg=ImageOps.fit(ImageOps.exif_transpose(source).convert('RGB'),(1280,720),method=Image.Resampling.LANCZOS)
    bg=ImageEnhance.Brightness(bg).enhance(.84)
    d=ImageDraw.Draw(bg,'RGBA')
    title=worker.clean_text(title)
    # Remove only generic editorial suffixes, never a model number or a condition.
    title=re.sub(r'\s+[–—-]\s+(?:was (?:du|Sie|Nutzer) jetzt wissen (?:musst|müssen)|das (?:musst du|müssen Sie) wissen|alles Wichtige im Überblick|einfach erklärt)\s*[.!?]? in [(790,48),(1170,36)]:
        for size in range(72,min_size-1,-2):
            f=worker.font(size,True); lines=worker.wrap(d,title,f,panel-104); lh=math.ceil(size*1.17)
            if len(lines)*lh<=445 and all(d.textlength(line,font=f)<=panel-104 for line in lines):break
        else:continue
        break
    else:raise RuntimeError('Thumbnail-Titel passt nicht vollständig')
    d.rounded_rectangle((36,36,36+panel,684),radius=30,fill=(8,21,39,242))
    d.rounded_rectangle((36,36,48,684),radius=6,fill=(56,199,240,255))
    d.text((84,72),'MS RATGEBER' if not forecast else 'MS RATGEBER · EINSCHÄTZUNG',font=worker.font(30,True),fill=(115,220,255))
    y=136+(445-len(lines)*lh)//2
    for line in lines:
        d.text((84,y),line,font=f,fill='white');y+=lh
    d.text((84,622),domain,font=worker.font(28,True),fill=(184,216,237))
    bg.save(output,quality=91,optimize=True)


def main():
    job=json.loads(Path(os.environ.get('MSD_CLAIM_FILE') or 'worker/claimed_job.json').read_text(encoding='utf-8'))
    jid=job['id']; url=job['complete_url']; vid=''
    try:
        with tempfile.TemporaryDirectory() as tmp:
            td=Path(tmp); text,imgs=worker.fetch_article(job['article_url'],job.get('article_excerpt',''))
            images=[]
            for i,u in enumerate(dict.fromkeys([job.get('image_url','')]+imgs[:3])):
                path=td/f'img{i}.jpg'
                if u and worker.download_image(u,path):images.append(path)
            if not images:
                # Neutraler Hintergrund statt Ausfall wegen fehlenden Bildes.
                fallback=td/'neutral.jpg'
                Image.new('RGB',(1920,1080),(24,49,72)).save(fallback,quality=94)
                images.append(fallback)
            units=units_for(job['title'],text); domain=worker.domain_label(job['article_url'])
            thumb=td/'thumbnail.jpg'
            try:
                make_quality_thumbnail(images[0],job['title'],domain,thumb,speculative(job['title'],text))
            except RuntimeError as exc:
                print('Thumbnail layout fallback:',str(exc))
                with Image.open(images[0]) as src:
                    ImageOps.fit(src.convert('RGB'),(1280,720),method=Image.Resampling.LANCZOS).save(thumb,quality=94)
            frames_per_second=25; samples_per_frame=48000//frames_per_second
            slides=[]; lengths=[]
            with wave.open(str(td/'voice.wav'),'wb') as combined:
                combined.setnchannels(1);combined.setsampwidth(2);combined.setframerate(48000)
                for i,unit in enumerate(units):
                    seg=td/f'seg{i}';seg.mkdir(); raw=seg/'raw.wav'; normalized=seg/'normalized.wav'
                    worker.synthesize_voice(unit,raw,seg)
                    subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-ac','1','-ar','48000','-c:a','pcm_s16le',str(normalized)],check=True,timeout=30)
                    with wave.open(str(normalized),'rb') as source:
                        samples=source.getnframes(); pcm=source.readframes(samples)
                    frames=math.ceil(max(samples+12000,120000)/samples_per_frame)
                    padded=frames*samples_per_frame
                    combined.writeframes(pcm+b'\0'*(2*(padded-samples)))
                    slide=td/f'card{i:03}.jpg';card(images[i%len(images)],unit,slide,i+1,len(units),domain)
                    slides.append(slide);lengths.append(frames/frames_per_second)
            concat=td/'slides.txt';concat.write_text(''.join(f"file '{p}'\nduration {d:.2f}\n" for p,d in zip(slides,lengths))+f"file '{slides[-1]}'\n",encoding='utf-8')
            video=td/'video.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-i',str(td/'voice.wav'),'-vf','scale=1920:1080,format=yuv420p','-r','25','-c:v','libx264','-preset','fast','-crf','22','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(video)],check=True,timeout=600)
            vid=worker.upload_youtube(video,job)
            if not vid:raise RuntimeError('YouTube lieferte keine Video-ID')
            if not worker.complete(url,jid,True,video_id=vid):
                print('YouTube upload succeeded; WordPress confirmation missing. Video ID:',vid)
                return 1
            worker.set_thumbnail(vid,thumb,job['youtube_access_token'])
            return 0
    except Exception as exc:
        print('Worker error:',repr(exc))
        if not vid:worker.complete(url,jid,False,error=str(exc)[:700])
        return 1

if __name__=='__main__':sys.exit(main())
,'',title,flags=re.I)
    for panel,min_size in [(790,48),(1170,36)]:
        for size in range(72,min_size-1,-2):
            f=worker.font(size,True); lines=worker.wrap(d,title,f,panel-104); lh=math.ceil(size*1.17)
            if len(lines)*lh<=445 and all(d.textlength(line,font=f)<=panel-104 for line in lines):break
        else:continue
        break
    else:raise RuntimeError('Thumbnail-Titel passt nicht vollständig')
    d.rounded_rectangle((36,36,36+panel,684),radius=30,fill=(8,21,39,242))
    d.rounded_rectangle((36,36,48,684),radius=6,fill=(56,199,240,255))
    d.text((84,72),'MS RATGEBER',font=worker.font(30,True),fill=(115,220,255))
    y=136+(445-len(lines)*lh)//2
    for line in lines:
        d.text((84,y),line,font=f,fill='white');y+=lh
    d.text((84,622),domain,font=worker.font(28,True),fill=(184,216,237))
    bg.save(output,quality=91,optimize=True)


def main():
    job=json.loads(Path(os.environ.get('MSD_CLAIM_FILE') or 'worker/claimed_job.json').read_text(encoding='utf-8'))
    jid=job['id']; url=job['complete_url']; vid=''
    try:
        with tempfile.TemporaryDirectory() as tmp:
            td=Path(tmp); text,imgs=worker.fetch_article(job['article_url'],job.get('article_excerpt',''))
            images=[]
            for i,u in enumerate(dict.fromkeys([job.get('image_url','')]+imgs[:3])):
                path=td/f'img{i}.jpg'
                if u and worker.download_image(u,path):images.append(path)
            if not images:
                # Neutraler Hintergrund statt Ausfall wegen fehlenden Bildes.
                fallback=td/'neutral.jpg'
                Image.new('RGB',(1920,1080),(24,49,72)).save(fallback,quality=94)
                images.append(fallback)
            units=units_for(job['title'],text); domain=worker.domain_label(job['article_url'])
            thumb=td/'thumbnail.jpg'
            try:
                make_quality_thumbnail(images[0],job['title'],domain,thumb)
            except RuntimeError as exc:
                print('Thumbnail layout fallback:',str(exc))
                with Image.open(images[0]) as src:
                    ImageOps.fit(src.convert('RGB'),(1280,720),method=Image.Resampling.LANCZOS).save(thumb,quality=94)
            frames_per_second=25; samples_per_frame=48000//frames_per_second
            slides=[]; lengths=[]
            with wave.open(str(td/'voice.wav'),'wb') as combined:
                combined.setnchannels(1);combined.setsampwidth(2);combined.setframerate(48000)
                for i,unit in enumerate(units):
                    seg=td/f'seg{i}';seg.mkdir(); raw=seg/'raw.wav'; normalized=seg/'normalized.wav'
                    worker.synthesize_voice(unit,raw,seg)
                    subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-ac','1','-ar','48000','-c:a','pcm_s16le',str(normalized)],check=True,timeout=30)
                    with wave.open(str(normalized),'rb') as source:
                        samples=source.getnframes(); pcm=source.readframes(samples)
                    frames=math.ceil(max(samples+12000,120000)/samples_per_frame)
                    padded=frames*samples_per_frame
                    combined.writeframes(pcm+b'\0'*(2*(padded-samples)))
                    slide=td/f'card{i:03}.jpg';card(images[i%len(images)],unit,slide,i+1,len(units),domain)
                    slides.append(slide);lengths.append(frames/frames_per_second)
            concat=td/'slides.txt';concat.write_text(''.join(f"file '{p}'\nduration {d:.2f}\n" for p,d in zip(slides,lengths))+f"file '{slides[-1]}'\n",encoding='utf-8')
            video=td/'video.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',str(concat),'-i',str(td/'voice.wav'),'-vf','scale=1920:1080,format=yuv420p','-r','25','-c:v','libx264','-preset','fast','-crf','22','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(video)],check=True,timeout=600)
            vid=worker.upload_youtube(video,job)
            if not vid:raise RuntimeError('YouTube lieferte keine Video-ID')
            if not worker.complete(url,jid,True,video_id=vid):
                print('YouTube upload succeeded; WordPress confirmation missing. Video ID:',vid)
                return 1
            worker.set_thumbnail(vid,thumb,job['youtube_access_token'])
            return 0
    except Exception as exc:
        print('Worker error:',repr(exc))
        if not vid:worker.complete(url,jid,False,error=str(exc)[:700])
        return 1

if __name__=='__main__':sys.exit(main())
