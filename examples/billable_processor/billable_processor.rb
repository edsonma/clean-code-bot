class BillableProcessor
  def initialize(user, items)
    @user = user
    @items = items
  end

  def process
    total = calculate_total
    tax = calculate_tax(total)
    final_amount = total + tax

    save_to_database(final_amount)
    send_email(final_amount)

    final_amount
  end

  private

  def calculate_total
    @items.sum { |item| item[:price] * item[:quantity] }
  end

  def calculate_tax(total)
    total * 0.1
  end

  def save_to_database(amount)
    puts "Saving #{amount} to database..."
    # DB logic here
  end

  def send_email(amount)
    puts "Sending email to #{@user[:email]} for #{amount}..."
    # Email logic here
  end
end
