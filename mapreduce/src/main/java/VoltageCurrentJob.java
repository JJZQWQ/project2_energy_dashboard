import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class VoltageCurrentJob {
    public static class VoltageCurrentMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(record.packVoltage + "," + record.chargeCurrent);
            context.write(outKey, outValue);
        }
    }

    public static class VoltageCurrentReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double voltageSum = 0;
            double currentSum = 0;
            int count = 0;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                voltageSum += Double.parseDouble(parts[0]);
                currentSum += Double.parseDouble(parts[1]);
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(voltageSum / count) + "\t" + CsvUtils.format2(currentSum / count));
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("VoltageCurrentJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "voltage current statistics");
        job.setJarByClass(VoltageCurrentJob.class);
        job.setMapperClass(VoltageCurrentMapper.class);
        job.setReducerClass(VoltageCurrentReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_voltage_current", "record_hour", "avg_pack_voltage", "avg_charge_current");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

