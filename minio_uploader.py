import os
import logging
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError

load_dotenv()

logger = logging.getLogger(__name__)


class MinIOUploader:
    """MinIO/S3에 테스트 케이스 파일을 업로드하는 클래스"""
    
    def __init__(self):
        """MinIO/S3 클라이언트 초기화"""
        self.endpoint_url = os.getenv("MINIO_ENDPOINT")
        self.access_key = os.getenv("MINIO_ACCESS_KEY")
        self.secret_key = os.getenv("MINIO_SECRET_KEY")
        self.bucket_name = os.getenv("MINIO_BUCKET")
        self.use_ssl = os.getenv("MINIO_USE_SSL", "false").lower() == "true"
        
        if not all([self.endpoint_url, self.access_key, self.secret_key, self.bucket_name]):
            raise ValueError(
                "MinIO 설정이 .env 파일에 완전하지 않습니다. "
                "필수: MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY, MINIO_BUCKET"
            )
        
        # S3 클라이언트 초기화 (MinIO는 S3 호환 API 사용)
        self.s3_client = boto3.client(
            's3',
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            use_ssl=self.use_ssl
        )
        
        logger.info(f"MinIO 클라이언트 초기화 완료: {self.endpoint_url}, 버킷: {self.bucket_name}")
    
    def upload_testcase_file(
        self,
        local_file_path: Path,
        problem_id: str,
        testcase_number: int,
        file_type: str
    ) -> str:
        """
        테스트 케이스 파일을 MinIO에 업로드합니다.
        
        Args:
            local_file_path: 업로드할 로컬 파일 경로
            problem_id: 문제 ID
            testcase_number: 테스트 케이스 번호
            file_type: 파일 타입 ('in' 또는 'out')
        
        Returns:
            업로드된 파일의 S3 키
        
        Raises:
            FileNotFoundError: 로컬 파일이 존재하지 않을 때
            RuntimeError: 업로드 실패 시
        """
        if not local_file_path.exists():
            raise FileNotFoundError(f"업로드할 파일을 찾을 수 없습니다: {local_file_path}")
        
        # S3 키 생성: problem/{problemId}/1/{testcaseNumber}.{file_type}
        s3_key = f"problem/{problem_id}/1/{testcase_number}.{file_type}"
        
        try:
            # 파일 업로드
            with open(local_file_path, 'rb') as f:
                self.s3_client.upload_fileobj(
                    f,
                    self.bucket_name,
                    s3_key
                )
            
            logger.info(f"파일 업로드 완료: {s3_key}")
            return s3_key
        
        except ClientError as e:
            logger.error(f"MinIO 업로드 실패 (파일: {local_file_path}, 키: {s3_key}): {e}")
            raise RuntimeError(f"MinIO 업로드 실패: {e}")
        except Exception as e:
            logger.error(f"파일 업로드 중 예상치 못한 오류 (파일: {local_file_path}): {e}")
            raise RuntimeError(f"파일 업로드 중 오류: {e}")
    
    def upload_testcases(
        self,
        problem_id: str,
        problem_number: int,
        base_dir: str = "./temp"
    ) -> None:
        """
        특정 문제 번호의 모든 테스트 케이스 파일을 업로드합니다.
        
        Args:
            problem_id: 문제 ID
            problem_number: 문제 번호
            base_dir: 테스트 케이스 기본 디렉토리
        
        Raises:
            RuntimeError: 업로드 실패 시
        """
        base_path = Path(base_dir) / "testcase" / str(problem_number)

        # 보상 트랜잭션을 위해 일부러 예외 발생 
        raise Exception("test")
        
        if not base_path.exists():
            raise FileNotFoundError(f"테스트 케이스 디렉토리를 찾을 수 없습니다: {base_path}")
        
        # .in과 .out 파일 찾기
        in_files = sorted(base_path.glob("*.in"))
        out_files = sorted(base_path.glob("*.out"))
        
        if not in_files:
            raise FileNotFoundError(f"입력 파일을 찾을 수 없습니다: {base_path}")
        
        logger.info(f"테스트 케이스 업로드 시작 (문제 ID: {problem_id}, 문제 번호: {problem_number})")
        
        uploaded_count = 0
        
        try:
            # 입력 파일 업로드
            for in_file in in_files:
                testcase_number = int(in_file.stem)  # 파일명에서 번호 추출 (예: "1.in" -> 1)
                self.upload_testcase_file(in_file, problem_id, testcase_number, "in")
                uploaded_count += 1
            
            # 출력 파일 업로드
            for out_file in out_files:
                testcase_number = int(out_file.stem)  # 파일명에서 번호 추출 (예: "1.out" -> 1)
                self.upload_testcase_file(out_file, problem_id, testcase_number, "out")
                uploaded_count += 1
            
            logger.info(f"테스트 케이스 업로드 완료: {uploaded_count}개 파일 업로드됨")
        
        except Exception as e:
            logger.error(f"테스트 케이스 업로드 중 오류 발생: {e}")
            raise
