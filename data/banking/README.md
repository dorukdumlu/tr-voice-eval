# Banking and call-centre suite

102 short sentences of the kind a bank's or an insurer's voice agent says: amounts in lira and kuruş, interest
rates, due dates, opening hours, call-centre and mobile numbers, IBAN, account and card numbers, policy and claim
numbers, a number plate, ordinals, acronyms (EFT, KKDF, BSMV, KVKK) and phone-menu prompts. Written for this
repository; the names and numbers are made up.

`spoken` lists the accepted readings, separated by `|`. Where a number is an identifier rather than a quantity
(an account number, the last four digits of a card, an extension), digit by digit and in pairs are accepted along
with the number read whole, except where reading it whole is wrong (`b066`). An IBAN is accepted only digit by
digit. `TL` is read "lira"; `TRY` also "Türk lirası". Acronyms are read with Turkish letter names ("ka ka de fe"),
except SMS ("es em es"), and FAST, POS and PIN, which are said as words. K is "ka", not the alphabet name "ke":
in "ke ke de fe" or "ke ve ke ke" the letters are easy to mishear, and "ka ka de fe" is what callers hear.
espeak-ng says "ke" and fails `b036` and `b098` on that alone.

The readings were drafted with an AI assistant; I checked every one and corrected three (SMS, KKDF, KVKK). The
suite was committed before any system was run on it, and no reading has been changed after seeing a result.
