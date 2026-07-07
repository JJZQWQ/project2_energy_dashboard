import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class SocChargeRateJob {
    public static class SocRateMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null || record.rawChargeCurrent >= 0) {
                return;
            }
            outKey.set(String.format(java.util.Locale.US, "%02d", record.hourOfDay));
            outValue.set(record.recordTime + "," + record.soc);
            context.write(outKey, outValue);
        }
    }

    public static class SocRateReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            String firstTime = null;
            String lastTime = null;
            double firstSoc = 0;
            double lastSoc = 0;
            int count = 0;

            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                String recordTime = parts[0];
                double soc = Double.parseDouble(parts[1]);
                if (firstTime == null || recordTime.compareTo(firstTime) < 0) {
                    firstTime = recordTime;
                    firstSoc = soc;
                }
                if (lastTime == null || recordTime.compareTo(lastTime) > 0) {
                    lastTime = recordTime;
                    lastSoc = soc;
                }
                count++;
            }

            if (count > 1) {
                double minuteSpan = minuteDistance(firstTime, lastTime);
                double rate = minuteSpan > 0 ? (lastSoc - firstSoc) / minuteSpan : 0;
                outValue.set(CsvUtils.format2(rate) + "\t" + count);
                context.write(key, outValue);
            }
        }

        private static double minuteDistance(String start, String end) {
            int startMinute = toAbsoluteMinute(start);
            int endMinute = toAbsoluteMinute(end);
            return endMinute - startMinute;
        }

        private static int toAbsoluteMinute(String value) {
            int day = Integer.parseInt(value.substring(6, 8));
            int hour = Integer.parseInt(value.substring(8, 10));
            int minute = Integer.parseInt(value.substring(10, 12));
            return day * 24 * 60 + hour * 60 + minute;
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("SocChargeRateJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "soc charge rate statistics");
        job.setJarByClass(SocChargeRateJob.class);
        job.setMapperClass(SocRateMapper.class);
        job.setReducerClass(SocRateReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_soc_charge_rate", "record_hour", "avg_soc_charge_rate", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

