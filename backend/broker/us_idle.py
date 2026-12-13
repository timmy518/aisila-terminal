"""토스 미국 시세 대기 전환."""
from broker.channels import US_WANT
from broker.us_state import US

def us_idle(note):
    US.update(mode=note, src="", ws_syms=0, rest_syms=0)
    US_WANT.update(codes={}, at=0.0)
