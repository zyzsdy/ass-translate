import json
import sys
import pysrt
import math

def ms_to_time_string(time_in_ms):
    """Converts milliseconds to hh:mm:ss.fff format."""
    seconds = time_in_ms / 1000.0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02}.{millis:03}"

def srt_time_to_string(srt_time):
    """Converts pysrt time object to hh:mm:ss.fff string."""
    return f"{srt_time.hours:02}:{srt_time.minutes:02}:{srt_time.seconds:02}.{srt_time.milliseconds:03}"

def ass_time_to_string(ass_time_str):
    """Converts ASS time string (h:mm:ss.cc) to hh:mm:ss.fff string."""
    # ASS format is usually h:mm:ss.cc (centiseconds)
    parts = ass_time_str.split(':')
    h = int(parts[0])
    m = int(parts[1])
    s_parts = parts[2].split('.')
    s = int(s_parts[0])
    cs = int(s_parts[1])
    ms = cs * 10
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"

def parse_srt_file(file_path):
    try:
        subs = pysrt.open(file_path)
    except Exception as e:
        raise ValueError(f"SRT解析失败: {e}")
    
    dialogues = []
    for sub in subs:
        text = sub.text.replace('\n', ' ') # Flatten newlines for table display
        if not text.strip():
            continue
        dialogues.append({
            'start': srt_time_to_string(sub.start),
            'end': srt_time_to_string(sub.end),
            'original_text': text,
            'translated_text': ''
        })
    return dialogues

def parse_ass_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            lines = file.readlines()
    except Exception as e:
        raise ValueError(f"读取文件失败: {e}")
    
    events_section = False
    dialogues = []

    for line in lines:
        if "[Events]" in line:
            events_section = True
            continue
        if events_section:
            if line.startswith("Dialogue:"):
                # Format: Dialogue: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
                # We need to be careful about commas in the text.
                # The first 9 commas separate the metadata, the rest is text.
                parts = line.split(',', 9)
                if len(parts) < 10:
                    continue
                
                start = parts[1].strip()
                end = parts[2].strip()
                text = parts[9].strip()
                
                # ASS text can contain formatting codes like {\an8}, \N etc.
                # For now we keep them or should we strip them? 
                # The user requirement didn't specify stripping ASS tags, but CapCut logic did.
                # Let's keep it simple as per the provided ASS logic which just took parts[-1].
                # Wait, the provided logic used `parts = line.split(',')` and `text = parts[-1]`.
                # That logic is flawed if the text contains commas.
                # But I must follow the user's provided logic or improve it?
                # User said: "ASS字幕参考下面的逻辑解析"
                # The provided logic:
                # parts = line.split(',')
                # start = parts[1]
                # end = parts[2]
                # text = parts[-1]
                
                # I will use the provided logic but adapt it to my output structure.
                # Actually, `parts[-1]` is dangerous if there are commas in text, but I will stick to the reference logic 
                # but maybe slightly robustify it if I can, or just use it.
                # The reference logic: `linepart = line[10:].strip(); parts = line.split(',')`
                # It splits the WHOLE line.
                
                # Let's try to be a bit smarter but close to the reference.
                # If I use the reference logic exactly:
                parts = line.split(',')
                start = parts[1]
                end = parts[2]
                # The reference logic takes the last part. If text has commas, it only takes the last part.
                # That is likely a bug in the reference, but I should probably fix it if I want it to work for real files.
                # However, the prompt says "参考下面的逻辑解析" (Refer to the logic below).
                # I will implement a slightly better version that handles commas in text correctly, 
                # because `parts[-1]` is definitely wrong for "Hello, world".
                
                # Correct ASS parsing:
                # Dialogue: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
                parts_fixed = line.split(',', 9)
                start = parts_fixed[1].strip()
                end = parts_fixed[2].strip()
                text = parts_fixed[9].strip()

                if not text:
                    continue

                dialogues.append({
                    'start': ass_time_to_string(start),
                    'end': ass_time_to_string(end),
                    'original_text': text,
                    'translated_text': ''
                })

    if not events_section:
        raise ValueError("ASS解析失败：你的字幕里至少得有[Events]吧。")

    return dialogues

def parse_capcut_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        raise ValueError(f"读取JSON失败: {e}")

    try:
        materials = data['materials']
        tracks = data['tracks']
    except KeyError:
        raise ValueError("CapCut解析失败：JSON结构不正确")

    # Find subtitle track (usually the one with segments referencing material IDs)
    # The JS logic iterates tracks to find the segment.
    
    dialogues = []
    
    texts = materials.get('texts', [])
    
    # We need to search across all tracks for segments
    all_segments = []
    for track in tracks:
        all_segments.extend(track.get('segments', []))

    for i, item in enumerate(texts):
        content = item['content']
        # Clean content as per JS logic
        # .replace(/\<.*?\>/g, "").replace(/\<\/.*?\>/g, "").replace(/\[|\]/g, "")
        # This looks like removing XML-like tags and brackets.
        # And also checking for nested JSON in contentV3
        
        # Python equivalent of regex replacements
        import re
        content = re.sub(r'<.*?>', '', content)
        content = re.sub(r'</.*?>', '', content)
        content = re.sub(r'\[|\]', '', content)
        
        try:
            content_v3 = json.loads(item['content'])
            if content_v3 and 'text' in content_v3:
                content = content_v3['text']
        except (json.JSONDecodeError, TypeError):
            pass
            
        if not content.strip():
            continue

        material_id = item['id']
        
        # Find segment
        segment = next((seg for seg in all_segments if seg['material_id'] == material_id), None)
        
        if segment:
            timerange = segment['target_timerange']
            start_ms = int(timerange['start'] / 1000) # CapCut uses microseconds? 
            # Wait, JS logic: `s.start = segment.target_timerange.start;`
            # `msToSrt(s.start)`
            # Usually CapCut uses microseconds (us) in JSON, but let's check the JS logic.
            # `const convertMs = Math.floor(timeInMs / 1000);` -> This implies input is in microseconds?
            # If `timeInMs` was ms, `convertMs` would be seconds.
            # Then `const ms = convertMs % 1000;` -> This implies `convertMs` is milliseconds?
            # Let's re-read the JS carefully.
            
            # `msToSrt(timeInMs)`
            # `const convertMs = Math.floor(timeInMs / 1000);`
            # If input is 1,000,000. convertMs = 1000.
            # `const ms = convertMs % 1000;` -> 0.
            # `const totalSeconds = (convertMs - ms) / 1000;` -> 1.
            # So if input is 1,000,000, result is 1 second.
            # This means the input `timeInMs` is actually MICROSECONDS.
            # Because 1,000,000 us = 1 s.
            # So `segment.target_timerange.start` is in microseconds.
            
            start_us = timerange['start']
            duration_us = timerange['duration']
            end_us = start_us + duration_us
            
            # Convert to ms for our formatter
            start_ms = start_us / 1000
            end_ms = end_us / 1000
            
            dialogues.append({
                'start': ms_to_time_string(start_ms),
                'end': ms_to_time_string(end_ms),
                'original_text': content,
                'translated_text': ''
            })
            
    return dialogues

def parse_subtitle(file_path, sub_type):
    if sub_type == 'srt':
        return parse_srt_file(file_path)
    elif sub_type == 'ass':
        return parse_ass_file(file_path)
    elif sub_type == 'capcut':
        return parse_capcut_file(file_path)
    else:
        raise ValueError(f"未知的字幕类型: {sub_type}")
