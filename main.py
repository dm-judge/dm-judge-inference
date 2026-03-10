import os
import logging
import json
from llm_provider import LLMProvider
from prompt_loader import PromptLoader
from result_saver import ResultSaver
from test_case_manager import TestCaseManager
from kafka_provider import KafkaProvider
from kafka_listener import KafkaListener
from minio_uploader import MinIOUploader
from dotenv import load_dotenv

load_dotenv()

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def run_inference():
    """프롬프트를 로드하고, LLM 추론을 수행한 후, 결과를 저장하고 테스트 케이스를 생성합니다."""
    # 1. 프롬프트 로드
    logger.info("프롬프트 파일 로드 중...")
    prompt_loader = PromptLoader()
    prompt = prompt_loader.load()
    logger.info("프롬프트 파일 로드 완료")
    
    # 2. LLM 추론 수행
    logger.info("LLM 추론 수행 중...")
    llm_provider = LLMProvider()
    result = llm_provider.inference(prompt)
    logger.info("LLM 추론 완료")
    
    # 3. 결과 저장
    logger.info("결과를 output.json에 저장 중...")
    result_saver = ResultSaver()
    result_saver.save(result)
    logger.info("결과 저장 완료")
    
    # 4. 테스트 케이스 생성
    logger.info("테스트 케이스 생성 시작...")
    test_case_manager = TestCaseManager()
    test_case_manager.process_result(result)
    logger.info("테스트 케이스 생성 완료")
    
    # 결과 요약 출력
    problem_number = result.get("problemNumber")
    num_of_testcases = result.get("numOfTestcases")
    logger.info(
        f"전체 프로세스 완료! "
        f"문제 번호: {problem_number}, "
        f"테스트 케이스 개수: {num_of_testcases}"
    )
    
    return result


def handle_inference_request(topic: str, data: dict, key: str = None):
    """
    inference.requested 메시지를 처리합니다.
    
    Args:
        topic: 메시지 토픽
        data: 메시지 데이터
        key: 메시지 키
    """
    logger.info(f"inference.requested 메시지 수신 - 데이터: {json.dumps(data, ensure_ascii=False)}")
    
    kafka_provider = None
    try:
        # 추론 실행
        result = run_inference()
        
        # Kafka Provider 초기화
        kafka_provider = KafkaProvider()
        
        # USER_ID 가져오기
        user_id = os.getenv("USER_ID", "")
        
        # inference.completed 이벤트 발행
        # Kotlin 코드가 평탄화된 구조를 기대하므로 result의 모든 필드를 최상위로 평탄화
        completed_data = {
            "userId": user_id,
            **result  # result의 모든 필드를 최상위 레벨로 펼침
        }
        
        kafka_provider.publish("inference.completed", completed_data, key=key)
        logger.info(
            f"이벤트 발행 완료 - "
            f"이벤트 이름: inference.completed, "
            f"데이터: {json.dumps(completed_data, ensure_ascii=False)}"
        )
    
    except Exception as e:
        logger.error(f"추론 처리 중 오류 발생: {e}", exc_info=True)
        
        # 오류 발생 시에도 이벤트 발행
        if kafka_provider is None:
            kafka_provider = KafkaProvider()
        
        error_data = {
            "status": "error",
            "error": str(e)
        }
        
        try:
            kafka_provider.publish("inference.completed", error_data, key=key)
            logger.info(
                f"오류 이벤트 발행 완료 - "
                f"이벤트 이름: inference.completed, "
                f"데이터: {json.dumps(error_data, ensure_ascii=False)}"
            )
        except Exception as publish_error:
            logger.error(f"오류 이벤트 발행 실패: {publish_error}")
    
    finally:
        if kafka_provider:
            kafka_provider.close()


def handle_problem_created(topic: str, data: dict, key: str = None):
    """
    problem.created 메시지를 처리합니다.
    
    Args:
        topic: 메시지 토픽
        data: 메시지 데이터
        key: 메시지 키
    """
    logger.info(f"problem.created 메시지 수신 - 데이터: {json.dumps(data, ensure_ascii=False)}")
    
    problem_id = data.get("problemId")
    problem_number = data.get("problemNumber")
    
    if not problem_id or problem_number is None:
        logger.error(f"필수 필드가 없습니다: problemId={problem_id}, problemNumber={problem_number}")
        return
    
    kafka_provider = None
    try:
        # MinIO 업로더 초기화
        minio_uploader = MinIOUploader()
        
        # 테스트 케이스 파일 업로드
        logger.info(f"테스트 케이스 업로드 시작 (문제 ID: {problem_id}, 문제 번호: {problem_number})")
        minio_uploader.upload_testcases(problem_id, problem_number)
        logger.info(f"테스트 케이스 업로드 완료 (문제 ID: {problem_id})")
    
    except Exception as e:
        logger.error(f"테스트 케이스 업로드 실패 (문제 ID: {problem_id}): {e}", exc_info=True)
        
        # 업로드 실패 이벤트 발행
        try:
            if kafka_provider is None:
                kafka_provider = KafkaProvider()
            
            failed_data = {
                "problemId": problem_id
            }
            
            kafka_provider.publish("inference.testcase.upload.failed", failed_data, key=key)
            logger.info(
                f"이벤트 발행 완료 - "
                f"이벤트 이름: inference.testcase.upload.failed, "
                f"데이터: {json.dumps(failed_data, ensure_ascii=False)}"
            )
        except Exception as publish_error:
            logger.error(f"오류 이벤트 발행 실패: {publish_error}")
    
    finally:
        if kafka_provider:
            kafka_provider.close()


def message_router(topic: str, data: dict, key: str = None):
    """
    토픽에 따라 적절한 핸들러로 메시지를 라우팅합니다.
    
    Args:
        topic: 메시지 토픽
        data: 메시지 데이터
        key: 메시지 키
    """
    if topic == "inference.requested":
        handle_inference_request(topic, data, key)
    elif topic == "problem.created":
        handle_problem_created(topic, data, key)
    else:
        logger.warning(f"알 수 없는 토픽: {topic}")


def main():
    """Kafka 리스너를 시작하고 inference.requested와 problem.created 메시지를 대기합니다."""
    kafka_listener = None
    
    try:
        # Kafka 리스너 초기화
        logger.info("Kafka 리스너 초기화 중...")
        kafka_listener = KafkaListener()
        
        # inference.requested와 problem.created 토픽 구독
        kafka_listener.subscribe(["inference.requested", "problem.created"])
        
        # 메시지 수신 및 처리
        kafka_listener.listen(message_router)
    
    except KeyboardInterrupt:
        logger.info("프로그램 종료 (KeyboardInterrupt)")
    except Exception as e:
        logger.error(f"프로그램 실행 중 오류 발생: {e}", exc_info=True)
        raise
    finally:
        if kafka_listener:
            kafka_listener.close()
        logger.info("프로그램 종료 완료")


if __name__ == "__main__":
    main()
