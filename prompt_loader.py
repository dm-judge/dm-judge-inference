import os
from pathlib import Path


class PromptLoader:
    """프롬프트 파일을 로드하는 클래스"""
    
    def __init__(self, prompt_file: str = "prompt.md"):
        """
        Args:
            prompt_file: 로드할 프롬프트 파일 경로 (기본값: prompt.md)
        """
        self.prompt_file = prompt_file
    
    def load(self) -> str:
        """
        프롬프트 파일을 읽어서 문자열로 반환합니다.
        
        Returns:
            프롬프트 파일의 내용
        
        Raises:
            FileNotFoundError: 프롬프트 파일이 존재하지 않을 때
            IOError: 파일 읽기 중 오류가 발생할 때
        """
        prompt_path = Path(self.prompt_file)
        
        if not prompt_path.exists():
            raise FileNotFoundError(f"프롬프트 파일을 찾을 수 없습니다: {self.prompt_file}")
        
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                content = f.read()
            return content
        except IOError as e:
            raise IOError(f"프롬프트 파일 읽기 중 오류가 발생했습니다: {e}")
