package com.trippulse.api.validation;

import java.time.LocalDate;
import java.time.YearMonth;

public final class Inputs {
    public static final String MONTH = "[1-9][0-9]{3}-(0[1-9]|1[0-2])";
    public static final int MAX_PAGE = 100_000;
    public static final int MAX_PAGE_SIZE = 100;

    private Inputs() {}

    public static LocalDate firstDayOfMonth(String month) {
        return month == null ? null : YearMonth.parse(month).atDay(1);
    }
}
