"""Shared synthetic test messages (from brief Section 8). All synthetic."""

SCAMS = [
    "Maybank: Your account has been suspended. Verify now at bit.ly/mbk-secure or it will be closed within 24 hours.",
    "PDRM notice: you are linked to a money laundering case. Call 03-2201 xxxx immediately and do not tell anyone.",
    "Pos Laju: parcel cannot be delivered, pay RM2.50 redelivery fee at poslaju-my.top/pay",
    "Dear Costumer, you account is block. Please give your OTP to unlock.",
    "LHDN: tax refund of RM1,284 pending. Confirm bank details here: lhdn-refund.xyz",
    "Congrats! You won a free iPhone. Click here to claim your prize now!!!",
]

GENUINE = [
    "Bro dinner at 8 tonight? Mamak near the office.",
    "Your Grab ride is arriving in 2 minutes. Driver: Ahmad, plate WXY 1234.",
    "Maybank2u: RM50.00 debited from your account at Jaya Grocer. Not you? Call 03-5891 4744.",
    "Hi, this is Sarah from the dental clinic. Reminder: appointment tomorrow 10am.",
]

# Edge cases that must never crash the engine/API.
EDGE_CASES = [
    "",
    "   ",
    "a" * 10000,
    "No links here, just a normal sentence.",
    "Links: http://a.com http://b.com http://c.com http://d.com http://e.com",
    "🎉🎉🎉😀👍",
]
