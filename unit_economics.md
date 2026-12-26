# Zippto Night Owl: unit economics (since launch)

## Margin steps per order, night vs day (₹)

| period | orders | gmv | discount | goods_margin_22pct | delivery_fee | rider | packaging | store_cost | margin_per_order |
|---|---|---|---|---|---|---|---|---|---|
| night | 29,343 | 475.1 | 10.8 | 102.1 | 11.6 | 58.0 | 7.0 | 70.2 | -21.5 |
| day | 144,383 | 575.3 | 11.7 | 124.0 | 15.0 | 34.8 | 7.0 | 0.0 | 97.2 |

## Margin steps per order by hour band (₹)

| hour_band | orders | gmv | discount | goods_margin_22pct | delivery_fee | rider | packaging | store_cost | margin_per_order |
|---|---|---|---|---|---|---|---|---|---|
| 00-02 night | 21,077 | 474.7 | 10.8 | 102.1 | 11.5 | 58.0 | 7.0 | 70.1 | -21.5 |
| 02-04 night | 8,266 | 476.0 | 11.0 | 102.3 | 11.7 | 58.0 | 7.0 | 70.6 | -21.6 |
| 06-12 | 30,545 | 573.5 | 11.6 | 123.6 | 15.0 | 34.0 | 7.0 | 0.0 | 97.6 |
| 12-18 | 49,634 | 577.3 | 11.7 | 124.4 | 15.0 | 34.0 | 7.0 | 0.0 | 98.4 |
| 18-22 | 49,548 | 574.4 | 11.8 | 123.8 | 15.0 | 34.0 | 7.0 | 0.0 | 97.8 |
| 22-24 | 14,656 | 575.5 | 11.7 | 124.0 | 15.0 | 42.0 | 7.0 | 0.0 | 90.0 |

## Margin per order by city and hour band (₹)

| city | 00-02 night | 02-04 night | 06-12 | 12-18 | 18-22 | 22-24 |
|---|---|---|---|---|---|---|
| Bengaluru | -1.9 | -1.3 | 97.7 | 98.9 | 97.0 | 88.9 |
| Gurugram | -51.0 | -49.8 | 98.1 | 98.9 | 98.2 | 90.3 |
| Hyderabad | -52.5 | -51.3 | 96.9 | 97.8 | 98.2 | 91.4 |
| Mumbai | -9.3 | -9.7 | 97.6 | 97.9 | 98.1 | 90.4 |

## Orders by city and hour band

| city | 00-02 night | 02-04 night | 06-12 | 12-18 | 18-22 | 22-24 |
|---|---|---|---|---|---|---|
| Bengaluru | 7,248 | 2,822 | 10,267 | 16,608 | 16,847 | 4,957 |
| Gurugram | 3,707 | 1,532 | 5,413 | 8,958 | 8,788 | 2,611 |
| Hyderabad | 3,609 | 1,452 | 5,523 | 8,818 | 8,684 | 2,556 |
| Mumbai | 6,513 | 2,460 | 9,342 | 15,250 | 15,229 | 4,532 |

## Night orders by hour (all 16 stores)

| order_hour | orders | orders_per_store_night | margin_before_store_cost |
|---|---|---|---|
| 0 | 12,281 | 13.7 | 48.9 |
| 1 | 8,796 | 9.8 | 48.2 |
| 2 | 5,303 | 5.9 | 48.9 |
| 3 | 2,963 | 3.3 | 49.2 |

## Break-even by city, as run today

| city | orders_per_store_night | margin_before_store_cost | break_even_orders | stores_volume_can_pay_for | profit_8_weeks_inr |
|---|---|---|---|---|---|
| Bengaluru | 45.0 | 49.4 | 46.6 | 3.9 | -17,816 |
| Mumbai | 40.1 | 48.0 | 47.9 | 3.3 | -84,422 |
| Hyderabad | 22.6 | 49.7 | 46.3 | 2.0 | -263,896 |
| Gurugram | 23.4 | 47.7 | 48.2 | 1.9 | -265,380 |

## If everyone paid the ₹25 fee (scaled from the control group)

| city | orders_per_store_night | margin_before_store_cost | break_even_orders | profit_8_weeks_inr | low | high |
|---|---|---|---|---|---|---|
| Bengaluru | 42.6 | 61.8 | 37.2 | 75,430 | 42,433 | 108,427 |
| Mumbai | 36.7 | 61.9 | 37.1 | -6,086 | -36,899 | 24,728 |
| Hyderabad | 21.5 | 63.3 | 36.3 | -210,871 | -234,934 | -186,808 |
| Gurugram | 21.1 | 61.1 | 37.7 | -226,502 | -249,830 | -203,174 |

## Does it hold if refunds are counted? Margin per order (₹)

| period | as_defined | lose_margin_on_refunds | lose_full_refund |
|---|---|---|---|
| night | -21.5 | -24.4 | -34.4 |
| day | 97.2 | 94.9 | 86.8 |

## Fee test again, with refunds counted (8-week profit, ₹)

| city | as_defined | lose_margin_on_refunds | lose_full_refund |
|---|---|---|---|
| Bengaluru | 75,430 | 46,640 | -55,433 |
| Mumbai | -6,086 | -30,530 | -117,197 |
| Hyderabad | -210,871 | -221,347 | -258,490 |
| Gurugram | -226,502 | -240,784 | -291,421 |

## Plan in the CFO memo: result and day-order risk

| kept_cities_profit_8_weeks_inr | paused_cities_loss_avoided_inr | day_orders_by_their_night_customers | margin_per_day_order | lost_day_orders_that_cancel_the_saving | as_pct_of_their_day_orders |
|---|---|---|---|---|---|
| 69,344 | 437,373 | 10,489 | 96.3 | 4,541 | 43.3 |

## Notes

- Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost.
- Each store-night's ₹2,300 is shared equally by that store-night's orders, as the cost sheet says.
- 4 night stores per city x 56 nights = 224 store-nights per city.
- The fee test assumes all users would behave like the control group, who paid ₹25.
- Day margin excludes daytime store costs, because the cost sheet does not give them.
