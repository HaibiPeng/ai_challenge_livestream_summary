#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSS上传工具
"""

import oss2
import os
from pathlib import Path
from typing import Optional

class OSSUploader:
    def __init__(self):
        """初始化OSS上传器"""
        self._load_env()
        self.access_key_id = os.getenv('OSS_ACCESS_KEY_ID')
        self.access_key_secret = os.getenv('OSS_ACCESS_KEY_SECRET')
        self.endpoint = os.getenv('OSS_ENDPOINT', 'https://oss-cn-hangzhou.aliyuncs.com')
        self.bucket_name = os.getenv('OSS_BUCKET_NAME')
        
        if not all([self.access_key_id, self.access_key_secret, self.bucket_name]):
            raise ValueError("请设置OSS相关环境变量: OSS_ACCESS_KEY_ID, OSS_ACCESS_KEY_SECRET, OSS_BUCKET_NAME")
        
        # 创建Auth对象
        auth = oss2.Auth(self.access_key_id, self.access_key_secret)
        
        # 创建Bucket对象
        self.bucket = oss2.Bucket(auth, self.endpoint, self.bucket_name)

    def _load_env(self, env_path: str = ".env"):
        try:
            p = Path(env_path)
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if not s or s.startswith("#"):
                        continue
                    if "=" in s:
                        k, v = s.split("=", 1)
                        k = k.strip()
                        v = v.strip()
                        if k and v and k not in os.environ:
                            os.environ[k] = v
        except Exception:
            pass
    
    def upload_file(self, local_file_path: str, object_name: Optional[str] = None) -> str:
        """
        上传文件到OSS
        
        Args:
            local_file_path: 本地文件路径
            object_name: OSS对象名称，如果不提供则使用文件名
            
        Returns:
            文件的公网URL
        """
        if not object_name:
            object_name = Path(local_file_path).name
        
        print(f"📤 上传文件到OSS: {local_file_path} -> {object_name}")
        
        # 上传文件
        self.bucket.put_object_from_file(object_name, local_file_path)
        try:
            # 设置对象ACL为公共读，确保可通过HTTP访问
            self.bucket.put_object_acl(object_name, oss2.OBJECT_ACL_PUBLIC_READ)
        except Exception:
            pass
        
        # 生成公网URL
        url = f"https://{self.bucket_name}.{self.endpoint.replace('https://', '')}/{object_name}"
        
        print(f"✅ 上传成功: {url}")
        return url

if __name__ == "__main__":
    uploader = OSSUploader()
    url = uploader.upload_file("test.mp3", "test_audio.mp3")
    print(f"文件URL: {url}")
