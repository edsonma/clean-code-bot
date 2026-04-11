# Calculator class responsible for calculating the total amount.
class Calculator
  # @param items [Array] the items to calculate the total for
  # @return [Float] the calculated total
  def calculate_total(items)
    items.sum { |item| item[:price] * item[:quantity] }
  end
end

# Abstract TaxCalculator class with a calculate_tax method.
class TaxCalculator
  # @param total [Float] the total amount
  # @return [Float] the calculated tax
  def calculate_tax(total)
    raise NotImplementedError
  end
end

# Concrete StandardTaxCalculator class for the standard tax calculation formula.
class StandardTaxCalculator < TaxCalculator
  # @param total [Float] the total amount
  # @return [Float] the calculated tax
  def calculate_tax(total)
    total * 0.1
  end
end

# DatabaseSaver class responsible for saving to the database.
class DatabaseSaver
  # @param amount [Float] the amount to save
  def save_to_database(amount)
    puts "Saving #{amount} to database..."
    # DB logic here
  end
end

# EmailSender class responsible for sending emails.
class EmailSender
  # @param user [Hash] the user to send the email to
  # @param amount [Float] the amount to include in the email
  def send_email(user, amount)
    puts "Sending email to #{user[:email]} for #{amount}..."
    # Email logic here
  end
end

# BillableProcessor class that depends on the Calculator, TaxCalculator, DatabaseSaver, and EmailSender abstractions.
class BillableProcessor
  # @param calculator [Calculator] the calculator to use
  # @param tax_calculator [TaxCalculator] the tax calculator to use
  # @param database_saver [DatabaseSaver] the database saver to use
  # @param email_sender [EmailSender] the email sender to use
  # @param user [Hash] the user to process for
  # @param items [Array] the items to process
  def initialize(calculator, tax_calculator, database_saver, email_sender, user, items)
    @calculator = calculator
    @tax_calculator = tax_calculator
    @database_saver = database_saver
    @email_sender = email_sender
    @user = user
    @items = items
  end

  # Process the billable items for the user.
  # @return [Float] the final amount
  def process
    total = @calculator.calculate_total(@items)
    tax = @tax_calculator.calculate_tax(total)
    final_amount = total + tax

    @database_saver.save_to_database(final_amount)
    @email_sender.send_email(@user, final_amount)

    final_amount
  end
end
