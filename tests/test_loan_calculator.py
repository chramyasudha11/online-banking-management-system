from decimal import Decimal
from routes.calculator import calculate_loan_repayment

def test_loan_repayment_calculator_handles_zero_interest():
    result = calculate_loan_repayment(Decimal('12000'), Decimal('0'), 12)
    assert result == {'payment': Decimal('1000.00'), 'total': Decimal('12000.00'), 'interest': Decimal('0.00')}

def test_loan_repayment_calculator_computes_positive_interest():
    result = calculate_loan_repayment(Decimal('120000'), Decimal('12'), 12)
    assert result['payment'] == Decimal('10661.85')
    assert result['total'] > Decimal('120000')
    assert result['interest'] == result['total'] - Decimal('120000')
