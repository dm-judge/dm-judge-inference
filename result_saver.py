import json
from pathlib import Path
from typing import Dict, Any


class ResultSaver:
    """LLM 추론 결과를 JSON 파일로 저장하는 클래스"""
    
    def __init__(self, output_file: str = "output.json"):
        """
        Args:
            output_file: 결과를 저장할 파일 경로 (기본값: output.json)
        """
        self.output_file = output_file
    
    def save(self, data: Dict[str, Any]) -> None:
        """
        딕셔너리 데이터를 JSON 파일로 저장합니다.
        
        Args:
            data: 저장할 딕셔너리 데이터
        
        Raises:
            IOError: 파일 쓰기 중 오류가 발생할 때
        """
        output_path = Path(self.output_file)
        
        try:
            # 디렉토리가 없으면 생성
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # JSON 파일로 저장 (한글 인코딩 및 들여쓰기 적용)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        except IOError as e:
            raise IOError(f"결과 파일 저장 중 오류가 발생했습니다: {e}")
