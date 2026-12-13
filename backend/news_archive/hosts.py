# """기사 서버별 대기 기준."""
# import socket
# import time

# SERVER_OF = {}  # 사이트 -> (그 사이트가 올라가 있는 서버의 주소, 알아본 때)


# def server_of(host):
#     """받는 간격(3초에 한 번)을 사이트 이름이 아니라 서버를 기준으로 두려고, 사이트가 올라가 있는 서버의 주소(IP)를 알아본다. 못 알아내면 사이트 이름 그대로.
#     여러 언론사가 한 서버를 같이 쓰는 호스팅이 있다: 사이트마다 3초씩 따로 세면 그 서버에는 요청이 몰려, 서버가 우리 쪽 주소를 통째로 막는다 (2026-10-10에 실제로 있었던 일)"""
#     hit = SERVER_OF.get(host)
#     if hit and time.time() - hit[1] < 3600: return hit[0]
#     try: server = sorted({a[4][0] for a in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})[0]
#     except Exception: server = host
#     SERVER_OF[host] = (server, time.time())
#     return server
