import subprocess
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class AnswerCodeExecutor:
    """정답 코드를 실행하여 테스트 케이스의 출력 파일을 생성하는 클래스"""
    
    def __init__(self, base_dir: str = "./temp", random_name: str = ""):
        """
        Args:
            base_dir: 작업 디렉토리 기본 경로
            random_name: 테스트 케이스 생성 시 사용된 랜덤 이름
        """
        self.base_dir = Path(base_dir).resolve()
        self.answer_dir = self.base_dir / "answer"
        self.testcase_dir = self.base_dir / "testcase"
        self.random_name = random_name
        # 프로젝트 루트 디렉토리 (현재 파일의 부모 디렉토리)
        self.project_root = Path(__file__).parent.resolve()
    
    def save_answer_code(self, answer_code: str) -> Path:
        """
        정답 코드를 파이썬 파일로 저장합니다.
        
        Args:
            answer_code: 저장할 정답 코드
        
        Returns:
            저장된 파일 경로
        """
        self.answer_dir.mkdir(parents=True, exist_ok=True)
        
        answer_file = self.answer_dir / f"{self.random_name}.py"
        
        with open(answer_file, "w", encoding="utf-8") as f:
            f.write(answer_code)
        
        logger.info(f"정답 코드 저장 완료: {answer_file}")
        return answer_file
    
    def execute_answer_code(
        self,
        answer_file: Path,
        problem_number: int,
        testcase_number: int,
        num_of_testcases: int
    ) -> Path:
        """
        정답 코드를 실행하여 특정 테스트 케이스의 출력 파일을 생성합니다.
        
        Args:
            answer_file: 실행할 정답 코드 파일 경로
            problem_number: 문제 번호
            testcase_number: 테스트 케이스 번호 (1부터 시작)
            num_of_testcases: 전체 테스트 케이스 개수
        
        Returns:
            생성된 출력 파일 경로
        
        Raises:
            RuntimeError: 코드 실행 중 오류가 발생할 때
        """
        # 입력 파일 경로
        input_file = self.testcase_dir / str(problem_number) / f"{testcase_number}.in"
        
        if not input_file.exists():
            raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {input_file}")
        
        # 출력 파일 경로
        output_file = self.testcase_dir / str(problem_number) / f"{testcase_number}.out"
        
        logger.debug(f"테스트 케이스 {testcase_number}/{num_of_testcases} 실행 중...")
        
        try:
            # 정답 코드 실행 (절대 경로 사용, cwd는 프로젝트 루트)
            answer_file_abs = answer_file.resolve()
            input_file_abs = input_file.resolve()
            with open(input_file_abs, "r", encoding="utf-8") as input_f:
                result = subprocess.run(
                    ["python", str(answer_file_abs)],
                    stdin=input_f,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    cwd=self.project_root
                )
            
            if result.returncode != 0:
                raise RuntimeError(
                    f"정답 코드 실행 실패 (테스트 케이스 {testcase_number}):\n"
                    f"stdout: {result.stdout}\n"
                    f"stderr: {result.stderr}"
                )
            
            # 출력 파일 저장
            output_file.parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(result.stdout)
            
            return output_file
        
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"정답 코드 실행 시간 초과 (테스트 케이스 {testcase_number}, 10초)")
        except Exception as e:
            raise RuntimeError(f"정답 코드 실행 중 오류 (테스트 케이스 {testcase_number}): {e}")
    
    def execute_all_test_cases(
        self,
        answer_code: str,
        problem_number: int,
        num_of_testcases: int
    ) -> None:
        """
        모든 테스트 케이스에 대해 정답 코드를 실행합니다.
        
        Args:
            answer_code: 정답 코드
            problem_number: 문제 번호
            num_of_testcases: 테스트 케이스 개수
        """
        logger.info(f"정답 코드 실행 시작... (문제 번호: {problem_number}, 테스트 케이스 개수: {num_of_testcases})")
        
        # 정답 코드 저장
        answer_file = self.save_answer_code(answer_code)
        
        # 각 테스트 케이스에 대해 실행
        for testcase_number in range(1, num_of_testcases + 1):
            self.execute_answer_code(
                answer_file,
                problem_number,
                testcase_number,
                num_of_testcases
            )
        
        logger.info(f"정답 코드 실행 완료. {num_of_testcases}개의 출력 파일 생성됨")
