"""Run python checks.py > calculated.csv to reproduce checks.csv using only Python 3."""
from datetime import date
import csv
import sys

rows = []
def row(notes, topic, calculation, value, unit, limit):
    rows.append([notes, topic, calculation, value, unit, limit])

def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days

def pct(n, d):
    return format(100 * n / d, '.1f')

receipts = 2860 + 5000 + 5400
row('1 and 2', 'Transfers', '2860 + 5000 + 5400', receipts, 'USD', 'Three court exhibits inspected. The receipt dates distinguish sending from payment.')
row('2', 'Four transfers', '13260 + 5000', receipts + 5000, 'USD', 'Includes the September 9 transfer in the indictment. Compare the commission financing study.')
row('4', 'Pay order', '2000-04-13 to 2000-05-29', days('2000-04-13', '2000-05-29'), 'days', 'Effective date to order date in plaintiffs filing. Bank posting date unresolved.')
row('4', 'Monthly pay change', '24075 - 11546', 24075 - 11546, 'SAR', 'March to April 2000 in plaintiffs filing. Total compensation includes allowances.')
row('4 and 5', 'Monthly increase', '100 * (24075 - 11546) / 11546', pct(24075-11546,11546), 'percent', 'Change relative to March. Never add separate allowance figures to the total.')
row('8', 'UAL put volume', '100 * 2000 / 2075', pct(2000,2075), 'percent', 'One adviser on September 6. Volume does not establish profit or knowledge.')
contracts = 388 + 365
row('11', 'AMR newsletter groups', '388 + 365', contracts, 'contracts', 'September 10. One group cited the newsletter. The second appeared on its subscriber list.')
row('11', 'AMR discrepancy', '763 - (388 + 365)', 763 - contracts, 'contracts', 'Printed total less sum of printed components. Any of the three numbers could be wrong.')
row('11', 'AMR series', '100 * 753 / 1535', pct(contracts,1535), 'percent', 'Within the single options series using the printed components.')
row('11', 'AMR daily volume', '100 * 753 / 2282', pct(contracts,2282), 'percent', 'All AMR puts that day using the same components.')
row('13', 'Principals Committee', '2001-01-25 to 2001-09-04', days('2001-01-25','2001-09-04'), 'days', 'Elapsed time to first meeting dedicated to al-Qaeda. Other work occurred earlier.')
row('16', 'Iraq contingency', '2001-09-11 to 2001-09-17', days('2001-09-11','2001-09-17'), 'days', 'Elapsed time from the attacks. The meeting did not authorize invasion.')

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', newline='')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['notes', 'subject', 'calculation', 'result', 'unit', 'scope'])
    writer.writerows(rows)
