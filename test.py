import json
import logging
from kafka_provider import KafkaProvider

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def send_inference_request():
    """inference.requested 토픽에 테스트 메시지를 발행합니다."""
    kafka_provider = None
    
    try:
        # Kafka Provider 초기화
        logger.info("Kafka Provider 초기화 중...")
        kafka_provider = KafkaProvider()
        
        # 테스트 메시지 데이터
        test_data = {
            "message": "inference.requested",
            "timestamp": None  # 필요시 타임스탬프 추가 가능
        }
        
        # inference.requested 토픽에 메시지 발행
        logger.info(f"inference.requested 토픽에 메시지 발행 중...")
        kafka_provider.publish("inference.requested", test_data)
        
        logger.info("테스트 메시지 발행 완료!")
    
    except Exception as e:
        logger.error(f"메시지 발행 중 오류 발생: {e}", exc_info=True)
        raise
    
    finally:
        if kafka_provider:
            kafka_provider.close()


if __name__ == "__main__":
    send_inference_request()
