import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Session(requests.Session):
    def request(self, method, url,json, **kwargs):
        logger.info(f"<<<<<<<<<<< 请求地址 {url} ")
        logger.info(f"<<<<<<<<<<< 请求名称 {json['operationName']}")
        resp = super().request(method, url, json=json,**kwargs)
        logger.info(f">>>>>>>>>>> 响应状态码: {resp.status_code} ")
        return resp