import java.io.IOException;
import java.util.Map;
import java.util.TreeMap;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class ChargeTimeDistributionJob {
    public static class DistributionMapper extends Mapper<Object, Text, Text, IntWritable> {
        private static final IntWritable ONE = new IntWritable(1);
        private final Text outKey = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.SessionRecord record = CsvUtils.parseSession(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(CsvUtils.chargeTimeRange(record.chargeTimeHours));
            context.write(outKey, ONE);
        }
    }

    public static class DistributionReducer extends Reducer<Text, IntWritable, Text, Text> {
        private final Map<String, Integer> counts = new TreeMap<>();
        private int total = 0;

        @Override
        protected void reduce(Text key, Iterable<IntWritable> values, Context context) {
            int count = 0;
            for (IntWritable value : values) {
                count += value.get();
            }
            counts.put(key.toString(), count);
            total += count;
        }

        @Override
        protected void cleanup(Context context) throws IOException, InterruptedException {
            for (Map.Entry<String, Integer> entry : counts.entrySet()) {
                double ratio = total == 0 ? 0 : entry.getValue() * 100.0 / total;
                context.write(new Text(entry.getKey()), new Text(entry.getValue() + "\t" + CsvUtils.format2(ratio)));
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("ChargeTimeDistributionJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "charge time distribution statistics");
        job.setJarByClass(ChargeTimeDistributionJob.class);
        job.setMapperClass(DistributionMapper.class);
        job.setReducerClass(DistributionReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setMapOutputValueClass(IntWritable.class);
        job.setOutputValueClass(Text.class);
        job.setNumReduceTasks(1);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_charge_time_distribution", "charge_time_range", "charge_count", "ratio_percent");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

