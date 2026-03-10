import os
import json
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from kafka import KafkaProducer
from kafka.errors import KafkaError

load_dotenv()

logger = logging.getLogger(__name__)


class KafkaProvider:
    """Kafka 메시지를 발행하는 클래스"""
    
    def __init__(self, bootstrap_servers: Optional[str] = None):
        """
        Args:
            bootstrap_servers: Kafka 서버 주소 (기본값: .env의 KAFKA_SERVER)
        """
        if bootstrap_servers is None:
            bootstrap_servers = os.getenv("KAFKA_SERVER", "localhost:9092")
        
        self.bootstrap_servers = bootstrap_servers
        self.producer = None
        self._initialize_producer()
    
    def _initialize_producer(self) -> None:
        """Kafka Producer 초기화"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=[self.bootstrap_servers],
                value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode('utf-8'),
                key_serializer=lambda k: k.encode('utf-8') if k else None
            )
            logger.info(f"Kafka Producer 초기화 완료: {self.bootstrap_servers}")
        except Exception as e:
            logger.error(f"Kafka Producer 초기화 실패: {e}")
            raise RuntimeError(f"Kafka Producer 초기화 실패: {e}")
    
    def publish(self, topic: str, data: Dict[str, Any], key: Optional[str] = None) -> None:
        """
        Kafka 토픽에 메시지를 발행합니다.
        
        Args:
            topic: 발행할 토픽 이름
            data: 발행할 데이터 (딕셔너리)
            key: 메시지 키 (선택사항)
        
        Raises:
            RuntimeError: 메시지 발행 중 오류가 발생할 때
        """
        try:
            future = self.producer.send(topic, value=data, key=key)
            # 메시지 발행 완료 대기
            record_metadata = future.get(timeout=10)
            
            logger.info(
                f"메시지 발행 완료 - "
                f"토픽: {topic}, "
                f"파티션: {record_metadata.partition}, "
                f"오프셋: {record_metadata.offset}, "
                f"데이터: {json.dumps(data, ensure_ascii=False)}"
            )
        except KafkaError as e:
            logger.error(f"Kafka 메시지 발행 실패 (토픽: {topic}): {e}")
            raise RuntimeError(f"Kafka 메시지 발행 실패: {e}")
        except Exception as e:
            logger.error(f"메시지 발행 중 예상치 못한 오류 (토픽: {topic}): {e}")
            raise RuntimeError(f"메시지 발행 중 오류: {e}")
    
    def close(self) -> None:
        """Kafka Producer 종료"""
        if self.producer:
            self.producer.close()
            logger.info("Kafka Producer 종료 완료")
