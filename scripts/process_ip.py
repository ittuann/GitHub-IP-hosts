"""Process IP addresses.

This module contains functions for processing IP addresses.

Note:
    File   : process_ip.py
    Author : ittuann <ittuann@outlook.com> (https://github.com/ittuann)
    License: Apache-2.0 License.
"""

import logging
import socket
import ssl
import time

from scripts.constants import MIN_SUCCESS_RATE
from scripts.get_ip import URLIPMapping

TLS_PORT = 443
TLS_TIMEOUT = 2.0
TLS_ATTEMPTS = 3


def create_ssl_context() -> ssl.SSLContext:
    """创建启用证书链与主机名校验的默认SSL上下文。

    Returns:
        ssl.SSLContext: 配置好证书校验的SSL上下文。
    """
    context = ssl.create_default_context()
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def tls_latency(
    ip: str,
    server_hostname: str,
    port: int = TLS_PORT,
    timeout: float = TLS_TIMEOUT,
    attempts: int = TLS_ATTEMPTS,
    ssl_context: ssl.SSLContext | None = None,
) -> float | None:
    """测量到指定IP的TCP+TLS握手耗时并校验SNI与服务器证书 (秒)。

    Parameters:
        ip (str): 目标IP地址。
        server_hostname (str): TLS SNI及证书校验使用的目标域名。
        port (int): 目标端口 默认为443。
        timeout (float): 单次连接与握手超时时间 (秒)。
        attempts (int): 尝试次数 取成功握手中的最小耗时。
        ssl_context (ssl.SSLContext | None): 可复用的SSL上下文 未提供时自动创建。

    Returns:
        float | None: 最小握手耗时 证书校验失败或全部连接失败时返回None。
    """
    hostname = server_hostname.strip().rstrip(".")
    if not hostname or hostname.startswith("."):
        logging.warning(f"无效的 SNI 主机名: {server_hostname}")
        return None

    context = ssl_context if ssl_context is not None else create_ssl_context()
    best: float | None = None
    for _ in range(attempts):
        start = time.perf_counter()
        try:
            with (
                socket.create_connection((ip, port), timeout=timeout) as sock,
                context.wrap_socket(sock, server_hostname=hostname),
            ):
                elapsed = time.perf_counter() - start
        except ssl.SSLCertVerificationError as e:
            logging.warning(f"{server_hostname} - {ip}: TLS/SNI 证书校验失败: {e}")
            return None
        except OSError:
            continue
        if best is None or elapsed < best:
            best = elapsed
    return best


def sort_ips_by_latency(ip_list: list[URLIPMapping]) -> list[URLIPMapping]:
    """校验每个URL的IP地址TLS/SNI连通性 并按握手耗时从快到慢排序。

    强制执行TLS握手与SNI证书校验 证书不匹配、无法连接的IP或无效占位项均被过滤剔除 不会出现在结果中。
    结果按URL排序 同一URL内按握手耗时升序排列。

    Parameters:
        ip_list (list[URLIPMapping]): 包含URL和IP地址的列表。

    Returns:
        list[URLIPMapping]: 仅包含通过校验的可达IP且按耗时升序排列的列表。
    """
    ips_per_url: dict[str, list[str]] = {}
    for record in ip_list:
        ips = ips_per_url.setdefault(record.url, [])
        if record.ip not in ips:
            ips.append(record.ip)

    ssl_context = create_ssl_context() if ips_per_url else None

    result: list[URLIPMapping] = []
    for url in sorted(ips_per_url):
        ips = ips_per_url[url]
        latencies: dict[str, float] = {}
        for ip in ips:
            if ip.strip().startswith("#"):
                continue
            latency = tls_latency(ip, server_hostname=url, ssl_context=ssl_context)
            logging.info(f"{url} - {ip}: TLS {TLS_PORT} (SNI={url}) 握手耗时: {latency}")
            if latency is not None:
                latencies[ip] = latency

        if not latencies:
            logging.warning(f"{url} 无法找到通过 TLS/SNI 校验的可连接 IP 地址，已剔除")
            continue

        ordered = sorted(latencies, key=lambda ip: latencies[ip])
        best = ordered[0]
        logging.info(f"{url} 最佳IP地址: {best}, 延迟: {latencies[best]}")
        result.extend(URLIPMapping(url, ip) for ip in ordered)

    return result


def check_min_resolution_rate(
    valid_ips: list[URLIPMapping],
    target_urls: list[str],
    min_rate: float = MIN_SUCCESS_RATE,
) -> bool:
    """校验成功获得可达IP的域名比例是否达到最低阈值。

    Parameters:
        valid_ips (list[URLIPMapping]): 通过TLS/SNI校验的可达IP列表。
        target_urls (list[str]): 目标解析域名列表。
        min_rate (float): 最低有效解析率阈值 取值范围[0.0, 1.0] 默认为0.8。

    Returns:
        bool: 达到或超过最低阈值返回True 否则记录错误日志并返回False。
    """
    unique_targets = set(target_urls)
    if not unique_targets:
        logging.error("目标域名列表为空，无法计算有效解析率")
        return False

    resolved_urls = {record.url for record in valid_ips if record.url in unique_targets}
    total_count = len(unique_targets)
    resolved_count = len(resolved_urls)
    rate = resolved_count / total_count

    logging.info(f"有效域名解析率: {resolved_count}/{total_count} ({rate:.1%}), 最低要求: {min_rate:.1%}")
    if rate < min_rate:
        failed_urls = sorted(unique_targets - resolved_urls)
        logging.error(
            f"有效域名解析率过低: {resolved_count}/{total_count} ({rate:.1%}) 低于最低阈值 {min_rate:.1%}，"
            f"终止更新 hosts。未获得有效可达 IP 的域名 ({len(failed_urls)}): {', '.join(failed_urls)}"
        )
        return False

    return True


def select_first_ip(ip_list: list[URLIPMapping]) -> list[URLIPMapping]:
    """选择每个URL的第一个IP地址。

    GitHub runners are placed in Azure. Ping doesn't work in azure by design.
    https://github.com/actions/runner-images/issues/1519#issuecomment-752644218

    Parameters:
        ip_list (list[URLIPMapping]): 包含URL和IP地址的列表。

    Returns:
        list[URLIPMapping]: 每个URL仅保留第一个IP地址的列表。
    """
    first_ips: dict[str, str] = {}
    for record in ip_list:
        if record.url not in first_ips:
            first_ips[record.url] = record.ip
            logging.info(f"{record.url} 第一个IP地址: {record.ip}")

    return [URLIPMapping(url, ip) for url, ip in first_ips.items()]


def select_limited_ips(ip_list: list[URLIPMapping], max_ips_per_url: int = 3) -> list[URLIPMapping]:
    """选择每个URL的限定数量的IP地址

    Parameters:
        ip_list (list[URLIPMapping]): 包含URL和IP地址的列表。
        max_ips_per_url (int): 每个URL允许的最大IP地址数量 默认为3。

    Returns:
        list[URLIPMapping]: 每个URL最多保留 max_ips_per_url 个IP地址的列表。
    """
    ips_per_url: dict[str, list[str]] = {}
    for record in ip_list:
        if record.url not in ips_per_url:
            ips_per_url[record.url] = [record.ip]
        elif len(ips_per_url[record.url]) < max_ips_per_url:
            ips_per_url[record.url].append(record.ip)

    result: list[URLIPMapping] = []
    for url, ips in ips_per_url.items():
        for ip in ips:
            result.append(URLIPMapping(url, ip))

    return result


def merge_deduplicate_ips(ips1: list[URLIPMapping], ips2: list[URLIPMapping]) -> list[URLIPMapping]:
    """合并并去重从两个API得到的IP地址。

    Parameters:
        ips1 (list[URLIPMapping]): 从第一个API得到的IP地址列表。
        ips2 (list[URLIPMapping]): 从第二个API得到的IP地址列表。

    Returns:
        list[URLIPMapping]: 合并并去重后按URL和IP排序的列表。
    """
    combined_ips: set[tuple[str, str]] = {(record.url, record.ip) for record in ips1}
    combined_ips.update({(record.url, record.ip) for record in ips2})

    sorted_ips: list[tuple[str, str]] = sorted(combined_ips, key=lambda x: (x[0], x[1]))
    return [URLIPMapping(url, ip) for url, ip in sorted_ips]


def format_host_strings(ip_list: list[URLIPMapping]) -> str:
    """将列表中的IP地址和URL转换为host格式的字符串 并确保每个URL的开头对齐。

    Parameters:
        ip_list (list[URLIPMapping]): 包含URL和IP地址的列表。

    Returns:
        str: 包含host格式的字符串。
    """
    host_strings: list[str] = []
    max_ip_length = max((len(record.ip) for record in ip_list), default=0)
    for record in ip_list:
        host_format = f"{record.ip.ljust(max_ip_length)} {record.url}"
        host_strings.append(host_format)

    return "\n".join(host_strings)
