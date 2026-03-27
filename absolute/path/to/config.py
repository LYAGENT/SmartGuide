# 微信支付配置
WECHAT_PAY_CONFIG = {
    'mchid': 'YOUR_MCH_ID',  # 商户号
    'private_key': 'PATH_TO_YOUR_PRIVATE_KEY.pem',  # 商户私钥文件路径
    'cert_serial_no': 'YOUR_CERT_SERIAL_NO',  # 证书序列号
    'apiv3_key': 'YOUR_API_V3_KEY',  # API v3密钥
    'notify_url': 'https://your-domain.com/api/v1/wechat-pay/notify'  # 支付回调地址
}