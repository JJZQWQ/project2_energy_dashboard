import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class ChargeCurrentStatsJob {
    public static class CurrentMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(Double.toString(record.chargeCurrent));
            context.write(outKey, outValue);
        }
    }

    public static class CurrentReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double sum = 0;
            double max = Double.NEGATIVE_INFINITY;
            int count = 0;
            for (Text value : values) {
                double current = Double.parseDouble(value.toString());
                sum += current;
                max = Math.max(max, current);
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(sum / count) + "\t" + CsvUtils.format2(max) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("ChargeCurrentStatsJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "charge current statistics");
        job.setJarByClass(ChargeCurrentStatsJob.class);
        job.setMapperClass(CurrentMapper.class);
        job.setReducerClass(CurrentReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_charge_current_stats", "record_hour", "avg_charge_current", "max_charge_current", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

