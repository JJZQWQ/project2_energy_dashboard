import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class AverageChargeSpeedJob {
    public static class SpeedMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.SessionRecord record = CsvUtils.parseSession(value.toString());
            if (record == null || record.chargeTimeHours <= 0) {
                return;
            }
            double speed = record.kwhTotal / record.chargeTimeHours;
            outKey.set(String.format(java.util.Locale.US, "%02d", record.startTime));
            outValue.set(Double.toString(speed));
            context.write(outKey, outValue);
        }
    }

    public static class SpeedReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double sum = 0;
            int count = 0;
            for (Text value : values) {
                sum += Double.parseDouble(value.toString());
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(sum / count) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("AverageChargeSpeedJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "average charge speed statistics");
        job.setJarByClass(AverageChargeSpeedJob.class);
        job.setMapperClass(SpeedMapper.class);
        job.setReducerClass(SpeedReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_average_charge_speed", "start_hour", "avg_charge_speed", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

