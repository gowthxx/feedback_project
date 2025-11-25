# TODO List for Feedback Project Fixes

## 1. Fix process_sheet.py Issues
- [x] Add missing import: from tensorflow.keras.preprocessing.sequence import pad_sequences
- [x] Update response_df path to "data/response_dataset.csv"
- [x] Remove redundant np.array() from pad_seq in classify_feedback
- [x] Add try-except around row processing to handle KeyError

## 2. Test process_sheet.py
- [ ] Run process_sheet.py and check logs/process_sheet.log for errors
- [ ] Verify DB inserts and email sending

## 3. Fix Dashboard Response Status
- [ ] Review feedback-dashboard/src/App.js or App.js to identify why response_sent shows "no" instead of "yes"
- [ ] Ensure API updates response_sent to TRUE after email sent
- [ ] Update dashboard to display correct status

## 4. Ensure Email Sending to gowtham4835@gmail.com
- [ ] Confirm SMTP settings and credentials
- [ ] Update sample data or ensure feedback email is gowtham4835@gmail.com if needed
- [ ] Test email delivery

## 5. General Testing
- [ ] Run full pipeline and verify end-to-end functionality
