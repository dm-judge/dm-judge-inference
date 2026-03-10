import os
import json
from typing import Dict, Any
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class LLMProvider:
    """OpenAI API를 사용하여 LLM 추론을 수행하는 클래스"""
    
    def __init__(self):
        """API 키를 환경 변수에서 로드하고 OpenAI 클라이언트 초기화"""
        api_key = os.getenv("API_KEY")
        if not api_key:
            raise ValueError("API_KEY가 .env 파일에 설정되지 않았습니다.")
        
        self.client = OpenAI(api_key=api_key)
    
    def inference(self, prompt: str, model: str = "gpt-4o") -> Dict[str, Any]:
        """
        프롬프트를 받아서 OpenAI API를 호출하고 결과를 반환합니다.
        
        Args:
            prompt: LLM에 전달할 프롬프트 문자열
            model: 사용할 모델명 (기본값: gpt-4o)
        
        Returns:
            API 응답을 파싱한 딕셔너리
        """
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            
            # JSON 응답을 파싱
            # 마크다운 코드 블록 형식(```json ... ```)이나 다른 텍스트가 포함될 수 있으므로
            # {로 시작하고 }로 끝나는 부분만 추출
            try:
                # 첫 번째 {의 위치 찾기
                start_idx = content.find('{')
                if start_idx == -1:
                    raise ValueError("응답에서 JSON 객체를 찾을 수 없습니다 (시작 중괄호 없음)")
                
                # 마지막 }의 위치 찾기 (뒤에서부터)
                end_idx = content.rfind('}')
                if end_idx == -1:
                    raise ValueError("응답에서 JSON 객체를 찾을 수 없습니다 (끝 중괄호 없음)")
                
                if start_idx >= end_idx:
                    raise ValueError("JSON 객체의 시작과 끝 위치가 올바르지 않습니다")
                
                # JSON 부분만 추출
                json_content = content[start_idx:end_idx + 1]
                result = json.loads(json_content)
                return result
            except json.JSONDecodeError as e:
                # JSON 파싱 실패 시 원본 텍스트를 반환
                raise ValueError(f"API 응답이 유효한 JSON 형식이 아닙니다: {e}\n응답 내용: {content}")
        
        except Exception as e:
            raise RuntimeError(f"OpenAI API 호출 중 오류가 발생했습니다: {e}")
