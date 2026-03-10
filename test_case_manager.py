import logging
from typing import Dict, Any
from test_case_generator import TestCaseGenerator
from answer_code_executor import AnswerCodeExecutor

logger = logging.getLogger(__name__)


class TestCaseManager:
    """테스트 케이스 생성 및 실행을 관리하는 클래스"""
    
    def __init__(self, base_dir: str = "./temp"):
        """
        Args:
            base_dir: 작업 디렉토리 기본 경로
        """
        self.base_dir = base_dir
        self.test_case_generator = TestCaseGenerator(base_dir)
        self.answer_code_executor = None
    
    def process_result(self, result: Dict[str, Any]) -> None:
        """
        LLM 추론 결과를 처리하여 테스트 케이스를 생성하고 정답 코드를 실행합니다.
        
        Args:
            result: LLM 추론 결과 딕셔너리
        """
        logger.info("테스트 케이스 처리 시작...")
        
        # 필수 필드 추출
        problem_number = result.get("problemNumber")
        num_of_testcases = result.get("numOfTestcases")
        input_generator_code = result.get("inputGeneratorCode")
        answer_code = result.get("answerCode")
        
        if not all([problem_number, num_of_testcases, input_generator_code, answer_code]):
            raise ValueError(
                "결과에 필수 필드가 없습니다: "
                "problemNumber, numOfTestcases, inputGeneratorCode, answerCode"
            )
        
        logger.info(f"필수 필드 확인 완료 (문제 번호: {problem_number}, 테스트 케이스 개수: {num_of_testcases})")
        
        # 랜덤 이름 가져오기
        random_name = self.test_case_generator.get_random_name()
        logger.debug(f"랜덤 이름 생성: {random_name}")
        
        # AnswerCodeExecutor 초기화 (같은 random_name 사용)
        self.answer_code_executor = AnswerCodeExecutor(self.base_dir, random_name)
        
        # 테스트 케이스 생성
        logger.info("입력 파일 생성 중...")
        testcase_dir = self.test_case_generator.generate_test_cases(
            input_generator_code,
            problem_number,
            num_of_testcases
        )
        logger.info(f"입력 파일 생성 완료: {testcase_dir}")
        
        # 정답 코드 실행
        logger.info("출력 파일 생성 중...")
        self.answer_code_executor.execute_all_test_cases(
            answer_code,
            problem_number,
            num_of_testcases
        )
        logger.info(f"출력 파일 생성 완료: {testcase_dir}")
