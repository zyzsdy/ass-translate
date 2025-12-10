import json
import requests
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Generator, Tuple, Union
from core.config import ConfigManager

DEFAULT_USER_PROMPT = """
待翻译内容（JSON格式）：
{{json}}
"""

class Translator:
    def __init__(self):
        self.config_manager = ConfigManager()
        self.config = self.config_manager.get_config()
        
    def _get_api_config(self):
        return self.config["api"]
        
    def _get_trans_config(self):
        return self.config["translation"]

    def _format_user_dict(self) -> str:
        user_dict = self.config.get("user_dictionary", [])
        if not user_dict:
            return "无"
        
        lines = []
        for item in user_dict:
            source = item.get("source", "")
            target = item.get("target", "")
            note = item.get("note", "")
            line = f"{source} -> {target}"
            if note:
                line += f" ({note})"
            lines.append(line)
        return "\n".join(lines)

    def send_trans_api(self, transbag: List[Dict[str, Any]], cancel_event: threading.Event = None) -> List[Dict[str, Any]]:
        # Prepare data
        orig_json = [{'id': i + 1, 'text': t['original_text']} for i, t in enumerate(transbag)]
        orig_json_string = json.dumps(orig_json, indent=4, ensure_ascii=False, separators=(', ', ': '))

        api_conf = self._get_api_config()
        trans_conf = self._get_trans_config()
        
        user_dict_str = self._format_user_dict()
        
        # Construct prompt
        system_prompt = trans_conf['system_prompt']
        system_prompt += "\n\n参考字典：\n" + user_dict_str + "\n"
        system_prompt += """
参考格式：

<Example Input>
{
  "result": [
    {
      "id": 1,
      "text": "Hello, world!"
    },
    {
      "id": 2,
      "text": "Goodbye, world!"
    },
    {
      "id": 3,
      "text": "Good morning, world!"
    }
  ]
}
</Example Input>
<Example Output>
{
  "result": [
    {
      "id": 1,
      "text": "你好，世界！"
    },
    {
      "id": 2,
      "text": "再见，世界！"
    },
    {
      "id": 3,
      "text": "早上好，世界！"
    }
  ]
}
</Example Output>
"""

        user_prompt = trans_conf.get('user_prompt', DEFAULT_USER_PROMPT)
        user_prompt = user_prompt.replace("{{json}}", orig_json_string)
        user_prompt = user_prompt.replace("{{user_dict}}", user_dict_str)

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_conf['api_key']}"
        }
        
        data = {
            "model": api_conf['model'],
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        }
        
        use_stream = trans_conf['use_stream']
        if use_stream:
            data['stream'] = True
        else:
            data['stream'] = False

        if trans_conf['use_json_schema']:
            data['response_format'] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "translation",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "result": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "integer"},
                                        "text": {"type": "string"}
                                    },
                                    "additionalProperties": False,
                                    "required": ["id", "text"]
                                }
                            }
                        },
                        "additionalProperties": False,
                        "required": ["result"]
                    }
                }
            }
        else:
            data['response_format'] = {
                "type": "json_object"
            }

        url = f"{api_conf['base_url']}/chat/completions"
        
        last_error = ""
        # Retry logic
        for _ in range(5):
            if cancel_event and cancel_event.is_set():
                raise Exception("Translation cancelled")

            succ = False
            response_json = ""
            try:
                if use_stream:
                    with requests.post(url, headers=headers, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), stream=True, timeout=60) as response:
                        if response.status_code != 200:
                            last_error = f"翻译API请求失败：{response.status_code} {response.text}"
                            print(f"Error: {last_error}")
                            continue

                        for chunk in response.iter_lines():
                            if cancel_event and cancel_event.is_set():
                                raise Exception("Translation cancelled")
                            if chunk:
                                decoded_chunk = chunk.decode('utf-8')
                                if decoded_chunk.startswith("data: "):
                                    try:
                                        chunk_data = json.loads(decoded_chunk[6:])
                                        if 'choices' in chunk_data:
                                            choices_delta = chunk_data['choices'][0]['delta']
                                            content = choices_delta.get('content', None)
                                            if content:
                                                response_json += content
                                                print(content, end='', flush=True)
                                    except json.JSONDecodeError:
                                        continue
                else:
                    response = requests.post(url, headers=headers, data=json.dumps(data, ensure_ascii=False).encode('utf-8'), timeout=60)
                    if response.status_code != 200:
                        last_error = f"翻译API请求失败：{response.status_code} {response.text}"
                        print(f"Error: {last_error}")
                        continue
                    response_data = response.json()
                    response_json = response_data['choices'][0]['message']['content']

            except Exception as e:
                last_error = f"翻译API请求失败：{e}"
                print(f"Error: {last_error}")
                continue

            try:
                # Clean up markdown
                clean_json = response_json.strip()
                if clean_json.startswith("```json"):
                    clean_json = clean_json[7:]
                elif clean_json.startswith("```"):
                    clean_json = clean_json[3:]
                
                if clean_json.endswith("```"):
                    clean_json = clean_json[:-3]
                
                clean_json = clean_json.strip()

                translated_obj = json.loads(clean_json)
                translated_list = translated_obj['result']
                succ = True
            except Exception as e:
                last_error = f"翻译结果解析失败：{e}"
                # print(f"Error: {last_error}")
                # print(response_json)
                continue

            if succ:
                try:
                    # Map back to transbag
                    # Note: transbag is a list of dicts, we update 'translated_text'
                    # The input transbag has 'original_text', we need to update 'translated_text'
                    # The API returns id (1-based) and text.
                    
                    # Create a map for easier lookup
                    res_map = {item['id']: item['text'] for item in translated_list}
                    
                    for i in range(len(transbag)):
                        # id is i + 1
                        if (i + 1) in res_map:
                            transbag[i]['translated_text'] = res_map[i + 1]
                            
                except Exception as e:
                    last_error = f"翻译结果json提取失败：{e}"
                    # print(f"Error: {last_error}")
                    succ = False
                    continue
                break
            else:
                pass
                # print("Warning: 翻译结果不完整，尝试重新请求API...")

        if not succ:
            raise Exception(last_error if last_error else "Unknown error")

        return transbag

    def translate_ass(self, dialogues: List[Dict[str, Any]], cancel_event: threading.Event = None) -> Generator[Tuple[Union[List[Dict[str, Any]], Exception], int], None, None]:
        trans_conf = self._get_trans_config()
        max_workers = trans_conf.get('workers_count', 3)
        
        # Prepare batches
        batches = []
        batch = []
        
        # We need to keep track of original indices to update the UI correctly
        # dialogues is a list of dicts.
        
        for i, dialogue in enumerate(dialogues):
            batch.append(dialogue)
            if len(batch) == 10:
                batches.append((batch.copy(), i - len(batch) + 1))
                batch = []

        if batch:
            batches.append((batch, len(dialogues) - len(batch)))

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_batch = {}
            for batch_data, start_index in batches:
                if cancel_event and cancel_event.is_set():
                    break
                future = executor.submit(self.send_trans_api, batch_data, cancel_event)
                future_to_batch[future] = start_index

            for future in as_completed(future_to_batch):
                if cancel_event and cancel_event.is_set():
                    break
                start_index = future_to_batch[future]
                try:
                    result_batch = future.result()
                    yield result_batch, start_index
                except Exception as e:
                    # Handle exception or yield empty/error
                    yield e, start_index
