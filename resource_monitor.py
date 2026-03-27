import psutil
import time
import datetime
import threading
import logging
from log_config import export_logger as logger
from database import get_db, get_spot_data_db
import traceback
import psutil  # 添加psutil库导入
from sqlalchemy import text  # 添加text函数导入

# 配置监控日志
monitor_logger = logging.getLogger('resource_monitor')
monitor_logger.setLevel(logging.INFO)
if not monitor_logger.handlers:
    handler = logging.FileHandler('/root/smart-tour-guide-server-python/logs/resource_monitor.log')
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    monitor_logger.addHandler(handler)

class ResourceMonitor:
    def __init__(self, interval=60):
        """初始化资源监控器
        
        Args:
            interval: 监控间隔（秒），默认为60秒
        """
        self.interval = interval
        self.running = False
        self.thread = None
        
    def start(self):
        """启动监控线程"""
        if self.running:
            monitor_logger.info("资源监控已经在运行中")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop)
        self.thread.daemon = True  # 设置为守护线程，主程序结束时自动退出
        self.thread.start()
        monitor_logger.info(f"资源监控已启动，监控间隔：{self.interval}秒")
    
    def stop(self):
        """停止监控线程"""
        if not self.running:
            return
        
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)  # 等待线程结束，最多等待5秒
        monitor_logger.info("资源监控已停止")
    
    def _monitor_loop(self):
        """监控循环，定期收集资源使用情况"""
        while self.running:
            try:
                # 收集并记录资源使用情况
                self._collect_and_log_resources()
            except Exception as e:
                monitor_logger.error(f"资源监控异常: {str(e)}")
                monitor_logger.error(traceback.format_exc())
            
            # 等待下一次监控
            for _ in range(self.interval):
                if not self.running:
                    break
                time.sleep(1)
    
    def _collect_and_log_resources(self):
        """收集并记录系统资源使用情况"""
        # 1. 收集系统基本资源信息
        system_info = self._get_system_resources()
        
        # 2. 收集数据库性能指标
        db_metrics = self._get_database_metrics()
        
        # 3. 合并所有指标并记录
        all_metrics = {**system_info, **db_metrics}
        
        # 格式化日志消息
        log_message = "系统资源监控数据："
        for key, value in all_metrics.items():
            log_message += f"{key}: {value}, "
        
        # 移除末尾的逗号和空格
        log_message = log_message.rstrip(', ')
        
        # 记录日志
        monitor_logger.info(log_message)
    
    def _get_system_resources(self):
        """获取系统资源使用情况"""
        # CPU使用率
        cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
        avg_cpu_percent = sum(cpu_percent) / len(cpu_percent) if cpu_percent else 0
        
        # 内存使用情况
        memory = psutil.virtual_memory()
        
        # 磁盘IO统计
        disk_io = psutil.disk_io_counters()
        
        # 网络IO统计
        net_io = psutil.net_io_counters()
        
        # 进程信息
        process_count = len(psutil.pids())
        
        # 返回格式化的资源信息
        return {
            "cpu_avg_percent": f"{avg_cpu_percent:.2f}%",
            "cpu_cores_percent": f"{cpu_percent}",
            "memory_used_percent": f"{memory.percent}%",
            "memory_used_gb": f"{memory.used / (1024**3):.2f}GB",
            "disk_read_mb": f"{(disk_io.read_bytes - getattr(self, '_last_disk_read', 0)) / (1024**2) / self.interval:.2f}MB/s",
            "disk_write_mb": f"{(disk_io.write_bytes - getattr(self, '_last_disk_write', 0)) / (1024**2) / self.interval:.2f}MB/s",
            "net_recv_mb": f"{(net_io.bytes_recv - getattr(self, '_last_net_recv', 0)) / (1024**2) / self.interval:.2f}MB/s",
            "net_sent_mb": f"{(net_io.bytes_sent - getattr(self, '_last_net_sent', 0)) / (1024**2) / self.interval:.2f}MB/s",
            "process_count": process_count
        }
        
        # 保存当前值用于计算下一次的速率
        self._last_disk_read = disk_io.read_bytes
        self._last_disk_write = disk_io.write_bytes
        self._last_net_recv = net_io.bytes_recv
        self._last_net_sent = net_io.bytes_sent
    
    def _get_database_metrics(self):
        """获取数据库性能指标"""
        metrics = {
            "db_main_connections": "unknown",
            "db_spot_data_connections": "unknown",
            "db_query_time": "unknown"
        }
        
        try:
            # 测试主数据库连接时间
            start_time = time.time()
            with next(get_db()) as db:
                # 执行简单查询测试连接
                result = db.execute(text("SELECT 1")).scalar()  # 使用text函数包装
            db_main_time = (time.time() - start_time) * 1000  # 转换为毫秒
            metrics["db_main_response_ms"] = f"{db_main_time:.2f}ms"
            
            # 测试景点数据库连接时间
            start_time = time.time()
            with next(get_spot_data_db()) as db:
                # 执行简单查询测试连接
                result = db.execute(text("SELECT 1")).scalar()  # 使用text函数包装
            db_spot_time = (time.time() - start_time) * 1000  # 转换为毫秒
            metrics["db_spot_response_ms"] = f"{db_spot_time:.2f}ms"
            
        except Exception as e:
            monitor_logger.error(f"获取数据库指标异常: {str(e)}")
        
        return metrics

# 创建全局监控实例
resource_monitor = ResourceMonitor(interval=60*10)  # 默认每分钟监控一次