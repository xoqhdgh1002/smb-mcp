"""Pydantic models for booking data."""
from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Booking(BaseModel):
    """단일 예약 레코드."""

    booking_id: str = Field(description="예약 식별자 (메일 Message-ID 또는 예약번호)")
    received_at: datetime = Field(description="알림 메일 수신 시각")
    guest_name: Optional[str] = Field(default=None, description="예약자 이름")
    guest_phone: Optional[str] = Field(default=None, description="예약자 연락처")
    party_size: Optional[int] = Field(default=None, description="인원수")
    checkin: Optional[datetime] = Field(default=None, description="체크인/방문 일시")
    checkout: Optional[datetime] = Field(default=None, description="체크아웃 일시 (숙박만)")
    place_name: Optional[str] = Field(default=None, description="업소명")
    memo: Optional[str] = Field(default=None, description="고객 요청사항")
    status: str = Field(default="confirmed", description="confirmed | cancelled | pending")
    raw_subject: Optional[str] = Field(default=None, description="원문 메일 제목")

    def summary(self) -> str:
        parts = []
        if self.checkin:
            parts.append(self.checkin.strftime("%m/%d %H:%M"))
        if self.guest_name:
            parts.append(self.guest_name)
        if self.party_size:
            parts.append(f"{self.party_size}인")
        if self.guest_phone:
            parts.append(self.guest_phone)
        return " · ".join(parts) if parts else self.booking_id
