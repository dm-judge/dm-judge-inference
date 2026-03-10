import os
import json
import logging
from typing import Callable, Optional, Dict, Any
from dotenv import load_dotenv
from kafka import KafkaConsumer
from kafka.errors import KafkaError

load_dotenv()

logger = logging.getLogger(__name__)


class KafkaListener:
    """Kafka 메시지를 구독하는 클래스"""
    
    def __init__(self, bootstrap_servers: Optional[str] = None, group_id: Optional[str] = None):
        """
        Args:
            bootstrap_servers: Kafka 서버 주소 (기본값: .env의 KAFKA_SERVER)
            group_id: Consumer Group ID (기본값: inference-consumer-group)
        """
        if bootstrap_servers is None:
            bootstrap_servers = os.getenv("KAFKA_SERVER", "localhost:9092")
        
        if group_id is None:
            group_id = "inference-consumer-group"
        
        self.bootstrap_servers = bootstrap_servers
        self.group_id = group_id
        self.consumer = None
        self._initialize_consumer()
    
    def _initialize_consumer(self) -> None:
        """Kafka Consumer 초기화"""
        try:
            self.consumer = KafkaConsumer(
                bootstrap_servers=[self.bootstrap_servers],
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                key_deserializer=lambda k: k.decode('utf-8') if k else None,
                auto_offset_reset='earliest',
                enable_auto_commit=True
            )
            logger.info(f"Kafka Consumer 초기화 완료: {self.bootstrap_servers}, Group ID: {self.group_id}")
        except Exception as e:
            logger.error(f"Kafka Consumer 초기화 실패: {e}")
            raise RuntimeError(f"Kafka Consumer 초기화 실패: {e}")
    
    def subscribe(self, topics: list[str]) -> None:
        """
        구독할 토픽을 설정합니다.
        
        Args:
            topics: 구독할 토픽 이름 리스트
        """
        try:
            self.consumer.subscribe(topics)
            logger.info(f"토픽 구독 완료: {topics}")
        except Exception as e:
            logger.error(f"토픽 구독 실패: {e}")
            raise RuntimeError(f"토픽 구독 실패: {e}")
    
    def listen(self, message_handler: Callable[[str, Dict[str, Any], Optional[str]], None]) -> None:
        """
        메시지를 수신하고 처리합니다.
        
        Args:
            message_handler: 메시지를 처리할 함수 (topic, data, key) -> None
        """
        logger.info("Kafka 메시지 수신 대기 중...")
        
        try:
            for message in self.consumer:
                topic = message.topic
                data = message.value
                key = message.key
                
                logger.info(
                    f"메시지 수신 - "
                    f"토픽: {topic}, "
                    f"파티션: {message.partition}, "
                    f"오프셋: {message.offset}, "
                    f"키: {key}, "
                    f"데이터: {json.dumps(data, ensure_ascii=False)}"
                )
                
                try:
                    message_handler(topic, data, key)
                except Exception as e:
                    logger.error(f"메시지 처리 중 오류 발생: {e}", exc_info=True)
        
        except KafkaError as e:
            logger.error(f"Kafka 메시지 수신 중 오류: {e}")
            raise RuntimeError(f"Kafka 메시지 수신 중 오류: {e}")
        except KeyboardInterrupt:
            logger.info("메시지 수신 중단 (KeyboardInterrupt)")
        except Exception as e:
            logger.error(f"메시지 수신 중 예상치 못한 오류: {e}")
            raise RuntimeError(f"메시지 수신 중 오류: {e}")
    
    def close(self) -> None:
        """Kafka Consumer 종료"""
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka Consumer 종료 완료")
