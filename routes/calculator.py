from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request

calculator_bp = Blueprint('calculator', __name__)

def calculate_loan_repayment(principal, annual_rate, months):
    monthly_rate = annual_rate / Decimal(1200)
    factor = (1 + monthly_rate) ** months
    payment = principal / months if monthly_rate == 0 else principal * monthly_rate * factor / (factor - 1)
    total = payment * months
    return {'payment': payment.quantize(Decimal('0.01')), 'total': total.quantize(Decimal('0.01')), 'interest': (total - principal).quantize(Decimal('0.01'))}


@calculator_bp.route('/loan-calculator', methods=['GET', 'POST'])
def loan_calculator():
    result = None
    values = {'principal': '', 'rate': '9', 'months': '60'}
    if request.method == 'POST':
        values = {key: request.form.get(key, '').strip() for key in values}
        try:
            principal = Decimal(values['principal'])
            annual_rate = Decimal(values['rate'])
            months = int(values['months'])
            if not principal.is_finite() or not annual_rate.is_finite() or principal <= 0 or principal > 5000000 or annual_rate < 0 or annual_rate > 40 or not 1 <= months <= 360:
                raise ValueError
            result = calculate_loan_repayment(principal, annual_rate, months)
        except (InvalidOperation, ValueError, TypeError, ZeroDivisionError):
            result = {'error': 'Enter a valid amount, annual rate (0–40%), and term (1–360 months).'}
    return render_template('loan_calculator.html', values=values, result=result)
