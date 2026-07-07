import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class VoltageCurrentChangeRateJob {
    public static class ChangeRateMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(record.recordTime + "," + record.packVoltage + "," + record.chargeCurrent);
            context.write(outKey, outValue);
        }
    }

    public static class ChangeRateReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            String firstTime = null;
            String lastTime = null;
            double firstVoltage = 0;
            double lastVoltage = 0;
            double firstCurrent = 0;
            double lastCurrent = 0;
            int count = 0;

            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 3) {
                    continue;
                }
                String recordTime = parts[0];
                double voltage = Double.parseDouble(parts[1]);
                double current = Double.parseDouble(parts[2]);
                if (firstTime == null || recordTime.compareTo(firstTime) < 0) {
                    firstTime = recordTime;
                    firstVoltage = voltage;
                    firstCurrent = current;
                }
                if (lastTime == null || recordTime.compareTo(lastTime) > 0) {
                    lastTime = recordTime;
                    lastVoltage = voltage;
                    lastCurrent = current;
                }
                count++;
            }

            if (count > 1) {
                double voltageChange = lastVoltage - firstVoltage;
                double currentChange = lastCurrent - firstCurrent;
                outValue.set(CsvUtils.format2(voltageChange) + "\t" + CsvUtils.format2(currentChange) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("VoltageCurrentChangeRateJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "voltage current change rate statistics");
        job.setJarByClass(VoltageCurrentChangeRateJob.class);
        job.setMapperClass(ChangeRateMapper.class);
        job.setReducerClass(ChangeRateReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_voltage_current_change_rate", "record_hour", "pack_voltage_change", "charge_current_change", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

