import java.util.ArrayList;
import java.util.List;

final class CsvUtils {
    private CsvUtils() {
    }

    static String[] split(String line) {
        List<String> fields = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (c == '"') {
                quoted = !quoted;
            } else if (c == ',' && !quoted) {
                fields.add(current.toString().trim());
                current.setLength(0);
            } else {
                current.append(c);
            }
        }
        fields.add(current.toString().trim());
        return fields.toArray(new String[0]);
    }

    static boolean isHeader(String[] fields) {
        if (fields.length == 0) {
            return true;
        }
        String first = fields[0].toLowerCase();
        return first.contains("record_time")
            || first.contains("sessionid")
            || first.contains("esd")
            || first.contains("kwhtotal");
    }

    static BatteryRecord parseBattery(String line) {
        String[] fields = split(line);
        if (fields.length < 9 || isHeader(fields)) {
            return null;
        }

        int offset = looksLikeBatteryTime(fields[0]) ? 0 : 1;
        if (fields.length <= offset + 9 || !looksLikeBatteryTime(fields[offset])) {
            return null;
        }

        try {
            BatteryRecord record = new BatteryRecord();
            record.recordTime = fields[offset];
            record.hour = formatBatteryHour(record.recordTime);
            record.hourOfDay = parseHourOfDay(record.recordTime);
            record.soc = Double.parseDouble(fields[offset + 1]);
            record.packVoltage = Double.parseDouble(fields[offset + 2]);
            record.rawChargeCurrent = Double.parseDouble(fields[offset + 3]);
            record.chargeCurrent = Math.abs(record.rawChargeCurrent);
            record.maxCellVoltage = Double.parseDouble(fields[offset + 4]);
            record.minCellVoltage = Double.parseDouble(fields[offset + 5]);
            record.maxTemperature = Double.parseDouble(fields[offset + 6]);
            record.minTemperature = Double.parseDouble(fields[offset + 7]);
            record.availableEnergy = Double.parseDouble(fields[offset + 8]);
            record.availableCapacity = Double.parseDouble(fields[offset + 9]);
            return record;
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    static SessionRecord parseSession(String line) {
        String[] fields = split(line);
        if (fields.length < 8 || isHeader(fields)) {
            return null;
        }
        try {
            SessionRecord record = new SessionRecord();
            record.kwhTotal = Double.parseDouble(fields[1]);
            record.chargingFees = Double.parseDouble(fields[2]);
            record.created = fields[3];
            record.startTime = Integer.parseInt(toIntegerString(fields[5]));
            record.endTime = Integer.parseInt(toIntegerString(fields[6]));
            record.chargeTimeHours = Double.parseDouble(fields[7]);
            record.weekday = fields.length > 8 ? fields[8] : "";
            record.platform = fields.length > 9 ? fields[9] : "";
            return record;
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    static String socSegment(double soc) {
        if (soc < 20) {
            return "0-20%";
        }
        if (soc < 40) {
            return "20-40%";
        }
        if (soc < 60) {
            return "40-60%";
        }
        if (soc < 80) {
            return "60-80%";
        }
        return "80-100%";
    }

    static String chargeTimeRange(double hours) {
        if (hours < 0.5) {
            return "0-0.5h";
        }
        if (hours < 1) {
            return "0.5-1h";
        }
        if (hours < 2) {
            return "1-2h";
        }
        if (hours < 4) {
            return "2-4h";
        }
        if (hours < 8) {
            return "4-8h";
        }
        return "8h+";
    }

    static String performanceCategory(BatteryRecord record) {
        if (record.maxTemperature >= 45 || record.minTemperature <= -10) {
            return "temperature_risk";
        }
        if (record.packVoltage < 300 || record.packVoltage > 380) {
            return "voltage_risk";
        }
        if (record.chargeCurrent > 80) {
            return "current_risk";
        }
        if (record.soc < 20) {
            return "low_soc_watch";
        }
        return "normal";
    }

    static String format2(double value) {
        return String.format(java.util.Locale.US, "%.2f", value);
    }

    private static boolean looksLikeBatteryTime(String value) {
        return value != null && value.matches("\\d{14}");
    }

    private static String formatBatteryHour(String value) {
        return value.substring(0, 4) + "-" + value.substring(4, 6) + "-" + value.substring(6, 8)
            + " " + value.substring(8, 10) + ":00";
    }

    private static int parseHourOfDay(String value) {
        return Integer.parseInt(value.substring(8, 10));
    }

    private static String toIntegerString(String value) {
        int dot = value.indexOf('.');
        return dot >= 0 ? value.substring(0, dot) : value;
    }

    static final class BatteryRecord {
        String recordTime;
        String hour;
        int hourOfDay;
        double soc;
        double packVoltage;
        double rawChargeCurrent;
        double chargeCurrent;
        double maxCellVoltage;
        double minCellVoltage;
        double maxTemperature;
        double minTemperature;
        double availableEnergy;
        double availableCapacity;
    }

    static final class SessionRecord {
        double kwhTotal;
        double chargingFees;
        String created;
        int startTime;
        int endTime;
        double chargeTimeHours;
        String weekday;
        String platform;

        String date() {
            return created.length() >= 10 ? created.substring(0, 10) : created;
        }
    }
}
