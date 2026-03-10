import os
import subprocess
import uuid
import logging
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)


class TestCaseGenerator:
    """입력 생성 코드를 실행하여 테스트 케이스 파일을 생성하는 클래스"""
    
    def __init__(self, base_dir: str = "./temp"):
        """
        Args:
            base_dir: 작업 디렉토리 기본 경로
        """
        self.base_dir = Path(base_dir).resolve()
        self.input_generator_dir = self.base_dir / "inputGenerator"
        self.testcase_dir = self.base_dir / "testcase"
        self.random_name = str(uuid.uuid4())
        # 프로젝트 루트 디렉토리 (현재 파일의 부모 디렉토리)
        self.project_root = Path(__file__).parent.resolve()
    
    def save_input_generator_code(self, input_generator_code: str) -> Path:
        """
        입력 생성 코드를 파이썬 파일로 저장합니다.
        
        Args:
            input_generator_code: 저장할 입력 생성 코드
        
        Returns:
            저장된 파일 경로
        """
        self.input_generator_dir.mkdir(parents=True, exist_ok=True)
        
        generator_file = self.input_generator_dir / f"{self.random_name}.py"
        
        with open(generator_file, "w", encoding="utf-8") as f:
            f.write(input_generator_code)
        
        logger.info(f"입력 생성 코드 저장 완료: {generator_file}")
        return generator_file
    
    def create_testcase_directory(self, problem_number: int) -> Path:
        """
        테스트 케이스 디렉토리를 생성합니다.
        
        Args:
            problem_number: 문제 번호
        
        Returns:
            생성된 디렉토리 경로
        """
        testcase_problem_dir = self.testcase_dir / str(problem_number)
        testcase_problem_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"테스트 케이스 디렉토리 생성 완료: {testcase_problem_dir}")
        return testcase_problem_dir
    
    def execute_input_generator(
        self, 
        generator_file: Path, 
        problem_number: int, 
        num_of_testcases: int
    ) -> None:
        """
        입력 생성 코드를 실행하여 테스트 케이스 파일을 생성합니다.
        
        Args:
            generator_file: 실행할 입력 생성 코드 파일 경로
            problem_number: 문제 번호
            num_of_testcases: 생성할 테스트 케이스 개수
        
        Raises:
            RuntimeError: 코드 실행 중 오류가 발생할 때
        """
        # 테스트 케이스 디렉토리 생성
        testcase_dir = self.create_testcase_directory(problem_number)
        
        logger.info(f"입력 생성 코드 실행 중... (문제 번호: {problem_number}, 테스트 케이스 개수: {num_of_testcases})")
        
        # 환경 변수 설정 (코드에서 사용할 수 있도록)
        env = os.environ.copy()
        env["PROBLEM_NUMBER"] = str(problem_number)
        env["NUM_OF_TESTCASES"] = str(num_of_testcases)
        env["TESTCASE_DIR"] = str(testcase_dir)
        
        try:
            # 입력 생성 코드 실행
            # inputGeneratorCode가 ../testcase/ 경로를 사용하므로,
            # cwd를 inputGenerator 디렉토리로 설정하면 ../testcase/가 temp/testcase/를 가리킴
            generator_file_abs = generator_file.resolve()
            result = subprocess.run(
                ["python", str(generator_file_abs)],
                cwd=self.input_generator_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                raise RuntimeError(
                    f"입력 생성 코드 실행 실패:\n"
                    f"stdout: {result.stdout}\n"
                    f"stderr: {result.stderr}"
                )
            
            logger.info(f"입력 생성 코드 실행 완료. {num_of_testcases}개의 입력 파일 생성됨")
        
        except subprocess.TimeoutExpired:
            raise RuntimeError("입력 생성 코드 실행 시간 초과 (60초)")
        except Exception as e:
            raise RuntimeError(f"입력 생성 코드 실행 중 오류: {e}")
    
    def generate_test_cases(
        self, 
        input_generator_code: str, 
        problem_number: int, 
        num_of_testcases: int
    ) -> Path:
        """
        전체 테스트 케이스 생성 프로세스를 실행합니다.
        
        Args:
            input_generator_code: 입력 생성 코드
            problem_number: 문제 번호
            num_of_testcases: 생성할 테스트 케이스 개수
        
        Returns:
            생성된 테스트 케이스 디렉토리 경로
        """
        # 입력 생성 코드 저장
        generator_file = self.save_input_generator_code(input_generator_code)
        
        # 입력 생성 코드 실행
        self.execute_input_generator(generator_file, problem_number, num_of_testcases)
        
        # 테스트 케이스 디렉토리 반환
        return self.testcase_dir / str(problem_number)
    
    def get_random_name(self) -> str:
        """생성된 랜덤 이름을 반환합니다."""
        return self.random_name
